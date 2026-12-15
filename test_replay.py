"""Integration test: run against PostgreSQL with python -m unittest test_replay."""
import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from psycopg2 import sql

from db import connect
from etl import process_log_file, process_song_file
from sql_queries import create_table_queries


class ReplayTest(unittest.TestCase):
    def test_out_of_order_replay(self):
        with tempfile.TemporaryDirectory() as d, closing(connect()) as conn, conn.cursor() as cur:
            # All DDL and data roll back when the connection closes, even on failure.
            schema = sql.Identifier('test_' + uuid4().hex)
            cur.execute(sql.SQL('CREATE SCHEMA {}').format(schema))
            cur.execute(sql.SQL('SET LOCAL search_path TO {}').format(schema))
            for query in create_table_queries:
                cur.execute(query)

            song = Path(d) / 'song.json'
            song.write_text(json.dumps(dict(song_id='s1', title='Known', duration=180,
                                            year=2018, artist_id='a1', artist_name='Band',
                                            artist_location='', artist_latitude=None,
                                            artist_longitude=None)))
            event = dict(page='NextSong', artist='Band', length=180, userId=1,
                         firstName='Ada', lastName='Li', gender='F', sessionId=7,
                         location='Boston', userAgent='demo')
            logs = []
            for ts, title, level in [(2000, 'Known', 'paid'), (1000, 'Unknown', 'free')]:
                path = Path(d) / f'{ts}.json'
                path.write_text(json.dumps(dict(event, ts=ts, song=title, level=level)))
                logs.append(path)

            for _ in range(2):
                process_song_file(cur, song)
                for path in logs:
                    process_log_file(cur, path)
                cur.execute('SELECT sp.song_id, sp.artist_id, sp.level, u.level FROM songplays sp '
                            'JOIN users u USING (user_id) JOIN time t USING (start_time) '
                            'ORDER BY sp.start_time')
                self.assertEqual(cur.fetchall(), [(None, None, 'free', 'paid'),
                                                   ('s1', 'a1', 'paid', 'paid')])
