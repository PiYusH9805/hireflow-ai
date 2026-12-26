
"""Unit tests for HireFlow AI Google OIDC authorization."""

import unittest
from unittest.mock import patch

from hireflow.services import authentication as auth


class AuthenticationTests(unittest.TestCase):

    def setUp(self):

        self.valid_auth_config = {
            "redirect_uri": "http://localhost:8501/oauth2callback",
            "cookie_secret": "test-cookie-secret",
            "client_id": "test-client-id",
            "client_secret": "test-client-secret",
            "server_metadata_url": (
                "https://accounts.google.com/.well-known/"
                "openid-configuration"
            ),
        }

    def test_oidc_configuration_accepts_all_required_values(self):

        with patch.object(
            auth,
            "_get_secret_section",
            return_value=self.valid_auth_config,
        ):
            self.assertTrue(auth.is_oidc_configured())

    def test_oidc_configuration_rejects_missing_client_secret(self):

        incomplete = dict(self.valid_auth_config)
        incomplete.pop("client_secret")

        with patch.object(
            auth,
            "_get_secret_section",
            return_value=incomplete,
        ):
            self.assertFalse(auth.is_oidc_configured())

    def test_allowed_emails_are_normalized(self):

        access_config = {
            "allowed_emails": [
                " Recruiter@Example.com ",
                "ADMIN@example.com",
                "",
                None,
                123,
            ]
        }

        with patch.object(
            auth,
            "_get_secret_section",
            return_value=access_config,
        ):
            self.assertEqual(
                auth.get_allowed_emails(),
                {
                    "recruiter@example.com",
                    "admin@example.com",
                },
            )

    def test_current_email_is_normalized(self):

        claims = {
            "is_logged_in": True,
            "email": "Recruiter@Example.com",
        }

        with patch.object(
            auth,
            "_get_user_claim",
            side_effect=lambda key, default=None: claims.get(
                key, default
            ),
        ):
            self.assertEqual(
                auth.get_current_user_email(),
                "recruiter@example.com",
            )

    def test_logged_out_user_has_no_current_email(self):

        claims = {
            "is_logged_in": False,
            "email": "recruiter@example.com",
        }

        with patch.object(
            auth,
            "_get_user_claim",
            side_effect=lambda key, default=None: claims.get(
                key, default
            ),
        ):
            self.assertIsNone(
                auth.get_current_user_email()
            )

    def test_verified_allowlisted_recruiter_is_authorized(self):

        claims = {
            "is_logged_in": True,
            "email": "Recruiter@Example.com",
            "email_verified": True,
        }

        with (
            patch.object(
                auth,
                "is_oidc_configured",
                return_value=True,
            ),
            patch.object(
                auth,
                "get_allowed_emails",
                return_value={"recruiter@example.com"},
            ),
            patch.object(
                auth,
                "_get_user_claim",
                side_effect=lambda key, default=None: claims.get(
                    key, default
                ),
            ),
        ):
            self.assertTrue(
                auth.is_recruiter_authorized()
            )

    def test_unverified_email_is_not_authorized(self):

        claims = {
            "is_logged_in": True,
            "email": "recruiter@example.com",
            "email_verified": False,
        }

        with (
            patch.object(
                auth,
                "is_oidc_configured",
                return_value=True,
            ),
            patch.object(
                auth,
                "get_allowed_emails",
                return_value={"recruiter@example.com"},
            ),
            patch.object(
                auth,
                "_get_user_claim",
                side_effect=lambda key, default=None: claims.get(
                    key, default
                ),
            ),
        ):
            self.assertFalse(
                auth.is_recruiter_authorized()
            )

    def test_non_allowlisted_email_is_not_authorized(self):

        claims = {
            "is_logged_in": True,
            "email": "unknown@example.com",
            "email_verified": True,
        }

        with (
            patch.object(
                auth,
                "is_oidc_configured",
                return_value=True,
            ),
            patch.object(
                auth,
                "get_allowed_emails",
                return_value={"recruiter@example.com"},
            ),
            patch.object(
                auth,
                "_get_user_claim",
                side_effect=lambda key, default=None: claims.get(
                    key, default
                ),
            ),
        ):
            self.assertFalse(
                auth.is_recruiter_authorized()
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
