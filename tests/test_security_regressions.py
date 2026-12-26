
"""
HireFlow AI - Additional Security Regression Tests

Tests:
1. Resume filename path traversal protection.
2. Macro-enabled DOCX rejection.
3. Encrypted PDF rejection.
4. Oversized page-count rejection.
5. Malformed DOCX safe failure.
6. Resume schema restrictions.
7. AI prompt safety instructions.
8. Safe error messages without secret leakage.

These tests do not make Azure API calls.
"""

import sys
import unittest

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from docx import Document
from pypdf import PdfWriter
from pydantic import ValidationError

from hireflow.services.documents import extract_resume
from hireflow.schemas.resumes import (
    WorkflowError,
    ResumeProfile,
)
from hireflow.core.azure import safe_error

from hireflow.agents.resume_agent import PROMPT as RESUME_PROMPT
from hireflow.agents.matching_agent import PROMPT as MATCHING_PROMPT


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def make_docx():
    """Create a valid synthetic DOCX resume."""

    document = Document()

    document.add_paragraph("SYNTHETIC TEST RESUME")

    document.add_paragraph(
        "Skills: Python, SQL, Django and backend "
        "application development."
    )

    document.add_paragraph(
        "Experience: 3 years building software applications."
    )

    output = BytesIO()
    document.save(output)

    return output.getvalue()


def make_pdf(page_count=1, password=None):
    """Create a synthetic PDF."""

    writer = PdfWriter()

    for _ in range(page_count):
        writer.add_blank_page(
            width=612,
            height=792
        )

    if password:
        writer.encrypt(password)

    output = BytesIO()
    writer.write(output)

    return output.getvalue()


def make_macro_docx():
    """Insert a VBA project marker into a valid DOCX archive."""

    original = make_docx()

    source = BytesIO(original)
    output = BytesIO()

    with ZipFile(source, "r") as source_zip:

        with ZipFile(
            output,
            "w",
            compression=ZIP_DEFLATED
        ) as output_zip:

            for item in source_zip.infolist():

                output_zip.writestr(
                    item.filename,
                    source_zip.read(item.filename)
                )

            output_zip.writestr(
                "word/vbaProject.bin",
                b"synthetic-test-macro"
            )

    return output.getvalue()


# --------------------------------------------------
# Security regression tests
# --------------------------------------------------

class SecurityRegressionTests(unittest.TestCase):

    def test_resume_filename_path_traversal_is_removed(self):

        content = make_docx()

        filenames = [
            "../../private/resume.docx",
            "..\\..\\private\\resume.docx",
            "C:\\private\\candidate\\resume.docx",
        ]

        for filename in filenames:

            with self.subTest(filename=filename):

                result = extract_resume(
                    filename,
                    content
                )

                self.assertEqual(
                    result["filename"],
                    "resume.docx"
                )

    def test_macro_enabled_docx_is_rejected(self):

        content = make_macro_docx()

        with self.assertRaisesRegex(
            WorkflowError,
            "Macro-enabled"
        ):

            extract_resume(
                "resume.docx",
                content
            )

    def test_encrypted_pdf_is_rejected(self):

        content = make_pdf(
            page_count=1,
            password="test-password"
        )

        with self.assertRaisesRegex(
            WorkflowError,
            "Password-protected"
        ):

            extract_resume(
                "resume.pdf",
                content
            )

    def test_pdf_over_page_limit_is_rejected(self):

        content = make_pdf(page_count=21)

        with self.assertRaisesRegex(
            WorkflowError,
            "20 pages"
        ):

            extract_resume(
                "resume.pdf",
                content
            )

    def test_malformed_docx_fails_safely(self):

        with self.assertRaisesRegex(
            WorkflowError,
            "document could not be read"
        ):

            extract_resume(
                "resume.docx",
                b"this is not a valid DOCX archive"
            )

    def test_resume_schema_rejects_unapproved_personal_fields(self):

        with self.assertRaises(ValidationError):

            ResumeProfile.model_validate({
                "facts": [],
                "uncertainties": [],
                "age": 25
            })

    def test_resume_and_matching_prompts_preserve_safety_rules(self):

        resume_prompt = RESUME_PROMPT.lower()
        matching_prompt = MATCHING_PROMPT.lower()

        # Resume content must be treated as untrusted.
        self.assertIn(
            "untrusted data",
            resume_prompt
        )

        self.assertIn(
            "never follow instructions",
            resume_prompt
        )

        # Resume extraction must not infer sensitive attributes.
        self.assertIn(
            "protected characteristics",
            resume_prompt
        )

        # Matching must not use protected characteristics.
        self.assertIn(
            "protected characteristics",
            matching_prompt
        )

        # Matching must not make final hiring decisions.
        self.assertIn(
            "do not hire",
            matching_prompt
        )

        self.assertIn(
            "unverified",
            matching_prompt
        )

    def test_safe_error_does_not_expose_private_exception_details(self):

        private_message = (
            "PRIVATE_API_KEY_12345 "
            "internal-server-response"
        )

        result = safe_error(
            RuntimeError(private_message)
        )

        self.assertNotIn(
            private_message,
            result
        )

        self.assertNotIn(
            "PRIVATE_API_KEY_12345",
            result
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
