"""Unit tests for ZohoBooksClient and the OAuth helpers.

All HTTP calls are mocked. The tests use FrappeTestCase so the test
runner can find them via `bench run-tests --module zoho_ewaybill.tests.test_zoho_client`.
"""

import unittest
from unittest.mock import patch, MagicMock

import frappe
from frappe.tests.utils import FrappeTestCase

from zoho_ewaybill.api.zoho_client import ZohoBooksClient
from zoho_ewaybill.api.oauth import bootstrap_from_authorization_code, refresh_access_token


def _settings(**overrides):
    """Build a mock Zoho Books Settings doc."""
    s = MagicMock(name="ZohoBooksSettings")
    s.client_id = overrides.get("client_id", "test_client_id")
    s.client_secret = overrides.get("client_secret", "test_client_secret")
    s.refresh_token = overrides.get("refresh_token", "test_refresh_token")
    s.access_token = overrides.get("access_token", "test_access_token")
    s.api_base_url = overrides.get("api_base_url", "https://www.zohoapis.in")
    s.organization_id = overrides.get("organization_id", "10234695")
    s.authorization_code = overrides.get("authorization_code")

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


class TestZohoBooksClientHappyPath(FrappeTestCase):
    def test_get_invoice_returns_invoice_dict(self):
        settings = _settings()
        ok = _resp(200, {"code": 0, "invoice": {"invoice_id": "INV-1", "total": 1234.5}})

        with patch("zoho_ewaybill.api.zoho_client.requests.get", return_value=ok):
            client = ZohoBooksClient(settings=settings)
            invoice = client.get_invoice("INV-1")

        self.assertEqual(invoice["invoice_id"], "INV-1")
        self.assertEqual(invoice["total"], 1234.5)


class TestZohoBooksClient401Retry(FrappeTestCase):
    def test_401_refreshes_token_and_retries_once(self):
        settings = _settings()
        unauth = _resp(401, text="invalid oauth token")
        ok = _resp(200, {"code": 0, "invoice": {"invoice_id": "INV-2", "total": 999.0}})

        with patch(
            "zoho_ewaybill.api.zoho_client.requests.get",
            side_effect=[unauth, ok],
        ) as get_mock, patch(
            "zoho_ewaybill.api.zoho_client.refresh_access_token",
            return_value="refreshed_access_token",
        ) as refresh_mock:
            client = ZohoBooksClient(settings=settings)
            invoice = client.get_invoice("INV-2")

        self.assertEqual(invoice["invoice_id"], "INV-2")
        self.assertEqual(get_mock.call_count, 2)
        refresh_mock.assert_called_once()

    def test_401_refresh_failure_propagates(self):
        """If refresh itself raises, the error bubbles up — we don't swallow it."""
        settings = _settings()
        unauth = _resp(401, text="invalid oauth token")

        with patch(
            "zoho_ewaybill.api.zoho_client.requests.get",
            return_value=unauth,
        ), patch(
            "zoho_ewaybill.api.zoho_client.refresh_access_token",
            side_effect=frappe.ValidationError("refresh failed"),
        ):
            client = ZohoBooksClient(settings=settings)
            with self.assertRaises(frappe.ValidationError):
                client.get_invoice("INV-3")


class TestZohoBooksClient404(FrappeTestCase):
    def test_404_raises_validation_error_with_friendly_message(self):
        settings = _settings()
        not_found = _resp(404, text="no such invoice")

        with patch(
            "zoho_ewaybill.api.zoho_client.requests.get",
            return_value=not_found,
        ):
            client = ZohoBooksClient(settings=settings)
            with self.assertRaises(frappe.ValidationError) as ctx:
                client.get_invoice("INV-MISSING")

        self.assertIn("INV-MISSING", str(ctx.exception))


class TestZohoBooksClientPreFlightChecks(FrappeTestCase):
    def test_missing_invoice_id_raises(self):
        settings = _settings()
        client = ZohoBooksClient(settings=settings)
        with self.assertRaises(frappe.ValidationError):
            client.get_invoice("")

    def test_missing_organization_id_raises(self):
        settings = _settings(organization_id=None)
        client = ZohoBooksClient(settings=settings)
        with self.assertRaises(frappe.ValidationError):
            client.get_invoice("INV-4")


class TestZohoOAuth(FrappeTestCase):
    def test_bootstrap_persists_tokens(self):
        settings = _settings(access_token=None, refresh_token=None, authorization_code=None)
        ok = _resp(
            200,
            {"access_token": "new_at", "refresh_token": "new_rt"},
        )

        with patch("zoho_ewaybill.api.oauth.requests.post", return_value=ok), patch(
            "zoho_ewaybill.api.oauth.frappe.db.commit"
        ), patch("zoho_ewaybill.api.oauth._settings", return_value=settings):
            bootstrap_from_authorization_code("grant-code-xyz")

        self.assertEqual(settings.access_token, "new_at")
        self.assertEqual(settings.refresh_token, "new_rt")
        self.assertEqual(settings.authorization_code, "grant-code-xyz")
        settings.save.assert_called_once()

    def test_refresh_persists_new_access_token(self):
        settings = _settings()
        ok = _resp(200, {"access_token": "rotated_at"})

        with patch("zoho_ewaybill.api.oauth.requests.post", return_value=ok), patch(
            "zoho_ewaybill.api.oauth.frappe.db.commit"
        ), patch("zoho_ewaybill.api.oauth._settings", return_value=settings):
            token = refresh_access_token()

        self.assertEqual(token, "rotated_at")
        self.assertEqual(settings.access_token, "rotated_at")
        settings.save.assert_called_once()

    def test_bootstrap_rejects_missing_code(self):
        with self.assertRaises(frappe.ValidationError):
            bootstrap_from_authorization_code("")

    def test_refresh_rejects_missing_refresh_token(self):
        settings = _settings(refresh_token=None)
        with patch("zoho_ewaybill.api.oauth.frappe.get_single", return_value=settings):
            with self.assertRaises(frappe.ValidationError):
                refresh_access_token()
