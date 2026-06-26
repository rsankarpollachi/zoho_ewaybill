"""OAuth helpers for Zoho Books (Self Client flow)."""

import requests
import frappe
from frappe import _

ZOHO_ACCOUNTS_URL = "https://accounts.zoho.in/oauth/v2/token"


def _settings():
    return frappe.get_single("Zoho Books Settings")


def bootstrap_from_authorization_code(authorization_code):
    """One-time auth: exchange auth code for refresh_token + access_token.

    Persists refresh_token, access_token, authorization_code on Zoho Books Settings.
    """
    if not authorization_code:
        frappe.throw(_("authorization_code is required"))

    settings = _settings()
    if not (settings.client_id and settings.client_secret):
        frappe.throw(
            _("client_id and client_secret must be set on Zoho Books Settings before bootstrap")
        )

    response = requests.post(
        ZOHO_ACCOUNTS_URL,
        data={
            "grant_type": "authorization_code",
            "code": authorization_code,
            "client_id": settings.client_id,
            "client_secret": settings.get_password("client_secret"),
        },
        timeout=30,
    )

    if response.status_code != 200:
        frappe.throw(
            _("Zoho token exchange failed (HTTP {0}): {1}").format(
                response.status_code, response.text
            )
        )

    data = response.json()
    if "error" in data:
        frappe.throw(
            _("Zoho OAuth error: {0}").format(data.get("error"))
        )

    refresh_token = data.get("refresh_token")
    access_token = data.get("access_token")
    if not refresh_token or not access_token:
        frappe.throw(
            _("Zoho token exchange response did not include both refresh_token and access_token")
        )

    settings.authorization_code = authorization_code
    settings.refresh_token = refresh_token
    settings.access_token = access_token
    settings.save(ignore_permissions=True)
    frappe.db.commit()
    return settings


def refresh_access_token():
    """Use stored refresh_token to obtain a new access_token. Persists it.

    Returns the new access_token string. Raises if refresh fails.
    """
    settings = _settings()
    if not settings.refresh_token:
        frappe.throw(
            _("No refresh_token set on Zoho Books Settings; run bootstrap_from_authorization_code first")
        )

    response = requests.post(
        ZOHO_ACCOUNTS_URL,
        data={
            "grant_type": "refresh_token",
            "refresh_token": settings.get_password("refresh_token"),
            "client_id": settings.client_id,
            "client_secret": settings.get_password("client_secret"),
        },
        timeout=30,
    )

    if response.status_code != 200:
        frappe.throw(
            _("Zoho token refresh failed (HTTP {0}): {1}").format(
                response.status_code, response.text
            )
        )

    data = response.json()
    if "error" in data:
        frappe.throw(
            _("Zoho OAuth refresh error: {0}").format(data.get("error"))
        )

    access_token = data.get("access_token")
    if not access_token:
        frappe.throw(_("Zoho refresh response did not include access_token"))

    settings.access_token = access_token
    settings.save(ignore_permissions=True)
    frappe.db.commit()
    return access_token
