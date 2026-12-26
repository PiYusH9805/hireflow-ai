"""Run: python -m unittest discover -s tests -v. Uses temporary databases only."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from hireflow.repositories import jobs as database
from hireflow.schemas.jobs import split_skills


def sample_job():
    return dict(title="Data Scientist", department="Data & Analytics", location="Bengaluru, India",
                work_mode="Hybrid", employment_type="Full-time", openings=2, experience=1,
                required_skills="Python, SQL, python", preferred_skills="Azure",
                description="Build and evaluate machine learning models with the product team.")


def field(elements, label):
    return next(element for element in elements if element.label == label)


class HireFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        directory = Path(self.temp.name)
        self.data_patch = patch.object(database, "DATA_DIR", directory)
        self.path_patch = patch.object(database, "DATABASE_PATH", directory / "hireflow.db")
        self.data_patch.start()
        self.path_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.addCleanup(self.path_patch.stop)
        database.init_database()

    def test_validation_rejects_invalid_data_before_write(self):
        for key, value in (("title", " "), ("required_skills", ",\n"),
                           ("openings", 0), ("experience", 1.5), ("work_mode", "Unknown")):
            with self.subTest(field=key):
                values = sample_job()
                values[key] = value
                with self.assertRaises(ValueError):
                    database.save_job(values)
        self.assertEqual(database.list_jobs(), [])
        self.assertEqual(split_skills("Python, SQL\npython, C++"), ["Python", "SQL", "C++"])

    def test_persistence_in_fresh_python_process_and_sql_text(self):
        values = sample_job()
        values["title"] = "Analyst'); DROP TABLE jobs; --"
        database.save_job(values)
        environment = dict(os.environ, HIREFLOW_DATA_DIR=self.temp.name)
        result = subprocess.run(
            [sys.executable, "-c", "from hireflow.repositories import jobs as database; database.init_database(); assert len(database.list_jobs()) == 1"],
            cwd=PROJECT_DIR, env=environment, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(database.list_jobs()[0]["title"], values["title"])

    def test_stale_edit_and_archive_protection(self):
        job_id = database.save_job(sample_job())
        database.save_job(sample_job(), job_id, revision=1)
        with self.assertRaises(ValueError):
            database.save_job(sample_job(), job_id, revision=1)
        database.change_status(job_id, 2, "Archived")
        with self.assertRaises(ValueError):
            database.save_job(sample_job(), job_id, revision=3)
        database.change_status(job_id, 3, "Draft")
        self.assertEqual(database.list_jobs()[0]["status"], "Draft")

    def test_ui_create_edit_filter_archive_restore_and_reload(self):
        app = AppTest.from_file(str(PROJECT_DIR / "app.py"), default_timeout=20).run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual([metric.value for metric in app.metric], ["0", "0", "0", "0"])
        app.sidebar.radio[0].set_value("Create job").run()
        field(app.button, "Save job draft").click().run()
        self.assertTrue(app.error)
        self.assertEqual(database.list_jobs(), [])
        values = sample_job()
        for label, key in (("Job title", "title"), ("Department", "department"),
                           ("Location / eligible region", "location")):
            field(app.text_input, label).set_value(values[key])
        for label, key in (("Required skills", "required_skills"),
                           ("Preferred skills (optional)", "preferred_skills"),
                           ("Job description", "description")):
            field(app.text_area, label).set_value(values[key])
        field(app.number_input, "Number of openings").set_value(2)
        field(app.button, "Save job draft").click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(database.list_jobs()), 1)
        self.assertTrue(app.success)

        field(app.text_input, "Job title").set_value("Senior Data Scientist")
        field(app.button, "Save changes").click().run()
        self.assertEqual(database.list_jobs()[0]["title"], "Senior Data Scientist")
        field(app.button, "Archive job").click().run()
        self.assertEqual(database.list_jobs()[0]["status"], "Archived")
        field(app.button, "Restore to draft").click().run()
        self.assertEqual(database.list_jobs()[0]["status"], "Draft")
        field(app.text_input, "Search title, department or location").set_value("no matching role").run()
        self.assertNotIn("selected_job", [element.key for element in app.selectbox])
        self.assertTrue(any("No jobs match" in item.value for item in app.info))
        app.sidebar.radio[0].set_value("Overview").run()
        self.assertEqual([metric.value for metric in app.metric], ["1", "0", "0", "0"])
        restarted = AppTest.from_file(str(PROJECT_DIR / "app.py"), default_timeout=20).run()
        self.assertEqual(len(restarted.exception), 0)
        self.assertEqual(restarted.metric[0].value, "1")


if __name__ == "__main__":
    unittest.main()
