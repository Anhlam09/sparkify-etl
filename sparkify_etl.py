"""Run the demo on a new database using the same modules as the manual steps."""
from create_tables import setup
from etl import main as load
from generate_data import DATA, make_logs, make_songs
from test_queries import main as report


def main():
    setup()
    if not DATA.exists():
        make_logs(make_songs())
        print(f"Generated sample data in {DATA}")
    load()
    report()


if __name__ == "__main__":
    main()
