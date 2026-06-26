"""Client for Zoho Books invoice API."""

import requests
import frappe
from frappe import _

from zoho_ewaybill.api.oauth import refresh_access_token


class ZohoBooksClient:
    def __init__(self, settings=None):
        self.settings = settings or frappe.get_single("Zoho Books Settings")
        self.api_base_url = (
            self.settings.api_base_url or "https://www.zohoapis.in"
        ).rstrip("/")
        self.organization_id = self.settings.organization_id

    def _access_token(self):
        token = self.settings.get_password("access_token")
        if not token:
            frappe.throw(
                _("No access_token set on Zoho Books Settings; complete the Zoho auth bootstrap first")
            )
        return token

    def get_invoice(self, invoice_id):
        """Fetch a Zoho Books invoice by id. Returns the invoice dict.

        Raises:
            frappe.ValidationError: if invoice_id is missing, organization_id is missing,
                the invoice returns 404, or any other HTTP error.
        """
        if not invoice_id:
            frappe.throw(_("invoice_id is required"), frappe.ValidationError)
        if not self.organization_id:
            frappe.throw(
                _("organization_id is not configured in Zoho Books Settings"),
                frappe.ValidationError,
            )

        url = f"{self.api_base_url}/books/v3/invoices/{invoice_id}"
        params = {"organization_id": self.organization_id}
        headers = {"Authorization": f"Zoho-oauthtoken {self._access_token()}"}

        response = requests.get(url, params=params, headers=headers, timeout=30)

        # 401 → refresh once, then retry exactly once
        if response.status_code == 401:
            refresh_access_token()
            headers["Authorization"] = (
                f"Zoho-oauthtoken {self.settings.get_password('access_token')}"
            )
            response = requests.get(url, params=params, headers=headers, timeout=30)

        if response.status_code == 404:
            frappe.throw(
                _("Zoho invoice {0} not found. Verify the Zoho Invoice ID is correct.").format(
                    invoice_id
                ),
                frappe.ValidationError,
            )

        if response.status_code != 200:
            frappe.throw(
                _("Zoho API error (HTTP {0}): {1}").format(
                    response.status_code, response.text
                ),
                frappe.ValidationError,
            )

        body = response.json()
        # Zoho Books wraps invoice payloads as {"code": 0, "invoice": {...}}
        return body.get("invoice") or body
