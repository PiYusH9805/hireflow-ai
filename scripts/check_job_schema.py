
import sys

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hireflow.repositories.jobs import (
    init_database,
    connection,
    DATABASE_PATH,
)


def main():

    print("\n========== DATABASE CHECK ==========\n")

    print("Database path:", DATABASE_PATH)

    init_database()

    with connection() as db:

        columns = db.execute(
            "PRAGMA table_info(jobs)"
        ).fetchall()

        column_names = [
            column["name"]
            for column in columns
        ]

        print("Job table columns:")

        for name in column_names:
            print("-", name)

        print(
            "\nOwner email column exists:",
            "owner_email" in column_names,
        )

        if "owner_email" in column_names:

            print("\nExisting job ownership:")

            rows = db.execute("""
                SELECT id, title, status, owner_email
                FROM jobs
                ORDER BY id DESC
                LIMIT 10
            """).fetchall()

            for row in rows:
                print(dict(row))

    print("\n========== CHECK COMPLETED ==========\n")


if __name__ == "__main__":
    main()
