"""Initialize a new Sparkify database, or explicitly reset its five tables."""
import argparse
from contextlib import closing

from psycopg2 import errors, sql

from db import DB_NAME, connect
from sql_queries import create_table_queries, drop_table_queries


def setup(reset=False):
    if not reset:
        with closing(connect("postgres")) as admin:
            admin.autocommit = True
            with admin.cursor() as cur:
                try:
                    cur.execute(sql.SQL("CREATE DATABASE {} WITH ENCODING 'utf8' TEMPLATE template0")
                                .format(sql.Identifier(DB_NAME)))
                except errors.DuplicateDatabase:
                    raise SystemExit(f"{DB_NAME!r} already exists; nothing changed. "
                                     "Use etl.py to reload or choose a new SPARKIFY_DB.") from None

    with closing(connect(DB_NAME)) as conn, conn, conn.cursor() as cur:
        if reset:
            for query in drop_table_queries:
                cur.execute(query)
        for query in create_table_queries:
            cur.execute(query)
    print(f"Initialized Sparkify tables in {DB_NAME!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true",
                        help="delete and recreate the five Sparkify tables in SPARKIFY_DB")
    setup(reset=parser.parse_args().reset)
