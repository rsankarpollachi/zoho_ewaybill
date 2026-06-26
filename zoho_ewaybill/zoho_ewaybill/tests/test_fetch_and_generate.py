"""End-to-end test for `fetch_and_generate_ewaybill`.

Both the Zoho HTTP layer (ZohoBooksClient) and India Compliance's
`_generate_e_waybill` are mocked. We exercise the real Sales Invoice
load/save + child-table mapping logic against FrappeTestCase's auto-created
`_Test` records.
"""

from unittest.mock import patch, MagicMock

import frappe
from frappe.tests.utils import FrappeTestCase

from zoho_ewaybill.api.sales_invoice_actions import (
    fetch_and_generate_ewaybill,
    _map_invoice_to_si,
    flt,
)


def _make_zoho_invoice():
    return {
        "invoice_id": "INV-ZOHO-1",
        "customer_name": "_Test Customer",
        "date": "2026-06-26",
        "due_date": "2026-07-26",
        "currency_code": "INR",
        "exchange_rate": 1.0,
        "reference_number": "PO-9001",
        "notes": "Imported from Zoho",
        "line_items": [
            {
                "item_id": "_Test Item",
                "name": "_Test Item",
                "description": "Test item description",
                "quantity": 2,
                "rate": 500,
                "line_item_total": 1000,
            }
        ],
    }


class TestFlt(FrappeTestCase):
    def test_flt_converts_numbers(self):
        self.assertEqual(flt("1.5"), 1.5)
        self.assertEqual(flt(2), 2.0)

    def test_flt_returns_default_on_bad_input(self):
        self.assertEqual(flt("abc"), 0.0)
        self.assertEqual(flt(None), 0.0)
        self.assertEqual(flt("abc", default=9), 9)


class TestMapInvoice(FrappeTestCase):
    def test_map_writes_header_and_items(self):
        si = frappe.new_doc("Sales Invoice")
        si.company = frappe.db.get_single_value("Global Defaults", "default_company")

        _map_invoice_to_si(si, _make_zoho_invoice())

        self.assertEqual(si.posting_date, "2026-06-26")
        self.assertEqual(si.due_date, "2026-07-26")
        self.assertEqual(si.currency, "INR")
        self.assertEqual(si.po_no, "PO-9001")
        self.assertEqual(si.remarks, "Imported from Zoho")
        self.assertEqual(len(si.items), 1)
        self.assertEqual(si.items[0].item_code, "_Test Item")
        self.assertEqual(si.items[0].qty, 2)
        self.assertEqual(si.items[0].rate, 500)
        self.assertEqual(si.items[0].amount, 1000)

    def test_map_skips_unknown_items_but_logs(self):
        si = frappe.new_doc("Sales Invoice")
        si.company = frappe.db.get_single_value("Global Defaults", "default_company")

        zoho = _make_zoho_invoice()
        zoho["line_items"] = [
            {"item_id": "_Test Item", "quantity": 1, "rate": 100, "line_item_total": 100},
            {"item_id": "_Does_Not_Exist_9999", "quantity": 1, "rate": 200, "line_item_total": 200},
        ]

        with patch("frappe.log_error") as log_mock:
            _map_invoice_to_si(si, zoho)

        # Only the known item is mapped
        self.assertEqual(len(si.items), 1)
        self.assertEqual(si.items[0].item_code, "_Test Item")
        log_mock.assert_called_once()

    def test_map_raises_on_empty_line_items(self):
        from frappe.exceptions import ValidationError

        si = frappe.new_doc("Sales Invoice")
        si.company = frappe.db.get_single_value("Global Defaults", "default_company")

        zoho = _make_zoho_invoice()
        zoho["line_items"] = []

        with self.assertRaises(ValidationError):
            _map_invoice_to_si(si, zoho)


class TestFetchAndGenerateEwayBill(FrappeTestCase):
    def _create_test_invoice(self):
        company = frappe.db.get_single_value("Global Defaults", "default_company")
        si = frappe.get_doc({
            "doctype": "Sales Invoice",
            "customer": "_Test Customer",
            "company": company,
            "zoho_invoice_id": "INV-ZOHO-1",
            "items": [
                {
                    "item_code": "_Test Item",
                    "qty": 1,
                    "rate": 100,
                }
            ],
        })
        si.insert(ignore_permissions=True)
        return si

    def test_end_to_end_happy_path(self):
        si = self._create_test_invoice()

        def fake_generate(doc, throw=False, force=False):
            # Simulate India Compliance writing the e-way bill fields.
            # India Compliance's actual custom field on Sales Invoice is `ewaybill`
            # (label "e-Waybill No."), not `ewaybill_number`.
            doc.db_set("ewaybill", "EWB-1234567890")
            doc.db_set("e_waybill_status", '{"ewbNo":"1234567890","ewayBillDate":"26/06/2026"}')

        with patch(
            "zoho_ewaybill.api.sales_invoice_actions.ZohoBooksClient"
        ) as MockClient, patch(
            "india_compliance.gst_india.utils.e_waybill._generate_e_waybill",
            side_effect=fake_generate,
        ) as mock_gen:
            MockClient.return_value.get_invoice.return_value = _make_zoho_invoice()

            result = fetch_and_generate_ewaybill(si.name)

        self.assertEqual(result["e_waybill_number"], "EWB-1234567890")
        self.assertIn("ewbNo", result["e_waybill_data"])
        mock_gen.assert_called_once()
        # call_args[0][0] is the doc passed to _generate_e_waybill
        passed_doc = mock_gen.call_args[0][0]
        self.assertEqual(passed_doc.doctype, "Sales Invoice")
        self.assertEqual(passed_doc.name, si.name)
        self.assertEqual(len(passed_doc.items), 1)

        # Reload SI from DB; the mapped items should have been saved
        reloaded = frappe.get_doc("Sales Invoice", si.name)
        self.assertGreaterEqual(len(reloaded.items), 1)
        self.assertEqual(reloaded.items[0].item_code, "_Test Item")

        # Cleanup
        si.delete(ignore_permissions=True)

    def test_rejects_missing_zoho_invoice_id(self):
        company = frappe.db.get_single_value("Global Defaults", "default_company")
        si = frappe.get_doc({
            "doctype": "Sales Invoice",
            "customer": "_Test Customer",
            "company": company,
            "items": [
                {
                    "item_code": "_Test Item",
                    "qty": 1,
                    "rate": 100,
                }
            ],
            # no zoho_invoice_id
        })
        si.insert(ignore_permissions=True)

        with self.assertRaises(frappe.ValidationError):
            fetch_and_generate_ewaybill(si.name)

        si.delete(ignore_permissions=True)

    def test_rejects_missing_sales_invoice_name(self):
        with self.assertRaises(frappe.ValidationError):
            fetch_and_generate_ewaybill("")

    def test_rejects_submitted_invoice(self):
        # Can't really submit a SI in a unit test without complex setup, so
        # simulate by setting docstatus via a mock
        si = self._create_test_invoice()
        with patch.object(frappe, "get_doc") as mock_get_doc:
            mock_si = MagicMock()
            mock_si.name = si.name
            mock_si.zoho_invoice_id = "INV-ZOHO-1"
            mock_si.docstatus = 1  # Submitted
            mock_get_doc.return_value = mock_si

            with self.assertRaises(frappe.ValidationError):
                fetch_and_generate_ewaybill(si.name)

        si.delete(ignore_permissions=True)
