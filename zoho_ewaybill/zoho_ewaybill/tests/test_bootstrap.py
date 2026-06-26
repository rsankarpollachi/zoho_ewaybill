"""Unit tests for the one-time Zoho auth bootstrap (`bootstrap_zoho_auth`).

All HTTP calls are mocked. Run via:
    bench --site canteen.localhost run-tests \\
        --app zoho_ewaybill \\
        --module zoho_ewaybill.tests.test_bootstrap
"""

from unittest.mock import patch, MagicMock

import frappe
from frappe.tests.utils import FrappeTestCase

from zoho_ewaybill.api.bootstrap import bootstrap_zoho_auth


def _settings(**overrides):
    s = MagicMock(name="ZohoBooksSettings")
    s.client_id = overrides.get("client_id", "test_client_id")
    s.client_secret = overrides.get("client_secret", "test_client_secret")
    s.refresh_token = overrides.get("refresh_token")
    s.access_token = overrides.get("access_token")
    s.authorization_code = overrides.get("authorization_code")
    s.api_base_url = overrides.get("api_base_url", "https://www.zohoapis.in")
    s.organization_id = overrides.get("organization_id", "10234695")

    pw_map = {
        "client_secret": s.client_secret,
        "refresh_token": s.refresh_token,
        "access_token": s.access_token,
    }

    def get_password(field):
        return pw_map.get(field)

    s.get_password = get_password
    return s


def _resp(status_code, payload=None, text=""):
    r = MagicMock()
    r.status_code = status_code
    r.text = text or (str(payload) if payload is not None else "")
    r.json = lambda p=payload: p
    return r


class TestBootstrapHappyPath(FrappeTestCase):
    def test_bootstrap_exchanges_code_and_persists_tokens(self):
        settings = _settings()
        ok = _resp(
            200,
            {
                "access_token": "1000.at_new",
                "refresh_token": "1000.rt_new",
                "expires_in": 3600,
                "token_type": "Bearer",
            },
        )

        with patch(
            "zoho_ewaybill.api.oauth.requests.post", return_value=ok
        ), patch("zoho_ewaybill.api.oauth._settings", return_value=settings), patch(
            "zoho_ewaybill.api.oauth.frappe.db.commit"
        ):
            result = bootstrap_zoho_auth("1000.grant_code_xyz")

        # tokens persisted
        self.assertEqual(settings.access_token, "1000.at_new")
        self.assertEqual(settings.refresh_token, "1000.rt_new")
        self.assertEqual(settings.authorization_code, "1000.grant_code_xyz")
        # save called once (no extra saves from refresh path)
        settings.save.assert_called_once_with(ignore_permissions=True)
        # returned the settings doc
        self.assertIs(result, settings)

    def test_bootstrap_sends_correct_post_payload(self):
        settings = _settings(
            client_id="cli_abc", client_secret="sec_xyz", api_base_url="https://www.zohoapis.in"
        )
        ok = _resp(
            200,
            {"access_token": "at", "refresh_token": "rt"},
        )

        captured = {}

        def fake_post(url, data=None, timeout=None):
            captured["url"] = url
            captured["data"] = data
            captured["timeout"] = timeout
            return ok

        with patch(
            "zoho_ewaybill.api.oauth.requests.post", side_effect=fake_post
        ), patch("zoho_ewaybill.api.oauth._settings", return_value=settings), patch(
            "zoho_ewaybill.api.oauth.frappe.db.commit"
        ):
            bootstrap_zoho_auth("grant_q")

        # URL is the Zoho accounts token endpoint
        self.assertEqual(captured["url"], "https://accounts.zoho.in/oauth/v2/token")
        # grant_type, code, client_id, client_secret all sent
        self.assertEqual(captured["data"]["grant_type"], "authorization_code")
        self.assertEqual(captured["data"]["code"], "grant_q")
        self.assertEqual(captured["data"]["client_id"], "cli_abc")
        self.assertEqual(captured["data"]["client_secret"], "sec_xyz")


class TestBootstrapErrorPaths(FrappeTestCase):
    def test_rejects_missing_authorization_code(self):
        with self.assertRaises(frappe.ValidationError):
            bootstrap_zoho_auth("")

    def test_rejects_missing_client_id(self):
        settings = _settings(client_id=None)
        with patch("zoho_ewaybill.api.oauth._settings", return_value=settings):
            with self.assertRaises(frappe.ValidationError):
                bootstrap_zoho_auth("grant_x")

    def test_rejects_missing_client_secret(self):
        settings = _settings(client_secret=None)
        with patch("zoho_ewaybill.api.oauth._settings", return_value=settings):
            with self.assertRaises(frappe.ValidationError):
                bootstrap_zoho_auth("grant_x")

    def test_raises_on_http_error(self):
        settings = _settings()
        bad = _resp(400, text="invalid_code")

        with patch("zoho_ewaybill.api.oauth.requests.post", return_value=bad), patch(
            "zoho_ewaybill.api.oauth._settings", return_value=settings
        ):
            with self.assertRaises(frappe.ValidationError) as ctx:
                bootstrap_zoho_auth("grant_y")

        self.assertIn("400", str(ctx.exception))
        settings.save.assert_not_called()

    def test_raises_on_oauth_error_in_json(self):
        settings = _settings()
        oauth_error = _resp(
            200,
            {"error": "invalid_code", "error_description": "code expired"},
        )

        with patch(
            "zoho_ewaybill.api.oauth.requests.post", return_value=oauth_error
        ), patch("zoho_ewaybill.api.oauth._settings", return_value=settings):
            with self.assertRaises(frappe.ValidationError) as ctx:
                bootstrap_zoho_auth("grant_z")

        self.assertIn("invalid_code", str(ctx.exception))
        settings.save.assert_not_called()

    def test_raises_on_missing_tokens_in_response(self):
        settings = _settings()
        incomplete = _resp(200, {"access_token": "only_at"})  # no refresh_token

        with patch(
            "zoho_ewaybill.api.oauth.requests.post", return_value=incomplete
        ), patch("zoho_ewaybill.api.oauth._settings", return_value=settings):
            with self.assertRaises(frappe.ValidationError):
                bootstrap_zoho_auth("grant_w")
        settings.save.assert_not_called()
