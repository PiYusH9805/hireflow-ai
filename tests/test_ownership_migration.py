
import sqlite3
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from hireflow.repositories import jobs


class OwnershipMigrationTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        directory = Path(self.temp.name)

        self.patches = [
            patch.object(jobs, "DATA_DIR", directory),
            patch.object(
                jobs,
                "DATABASE_PATH",
                directory / "hireflow.db",
            ),
        ]

        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

        self.addCleanup(self.temp.cleanup)

    def test_new_database_contains_owner_email(self):
        jobs.init_database()

        with jobs.connection() as db:
            columns = {
                row["name"]
                for row in db.execute(
                    "PRAGMA table_info(jobs)"
                )
            }

        self.assertIn("owner_email", columns)

    def test_existing_jobs_are_preserved(self):
        db = sqlite3.connect(jobs.DATABASE_PATH)

        try:

            db.execute("""
                CREATE TABLE jobs (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            db.execute("""
                INSERT INTO jobs
                (id, title, created_at, updated_at)
                VALUES (
                    101,
                    'Existing Developer Role',
                    '2026-01-01',
                    '2026-01-01'
                )
            """)

            db.commit()

        finally:
            db.close()

        jobs.init_database()

        with jobs.connection() as db:
            row = db.execute("""
                SELECT id, title, owner_email
                FROM jobs
                WHERE id=101
            """).fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row["title"], "Existing Developer Role")
        self.assertIsNone(row["owner_email"])

    def test_migration_is_idempotent(self):
        jobs.init_database()
        jobs.init_database()
        jobs.init_database()

        with jobs.connection() as db:
            columns = [
                row["name"]
                for row in db.execute(
                    "PRAGMA table_info(jobs)"
                )
            ]

            indexes = [
                row["name"]
                for row in db.execute(
                    "PRAGMA index_list(jobs)"
                )
            ]

        self.assertEqual(columns.count("owner_email"), 1)
        self.assertIn("idx_jobs_owner_email", indexes)


if __name__ == "__main__":
    unittest.main(verbosity=2)
