"""Sales Invoice server actions: Fetch from Zoho & Generate E-Way Bill."""

import frappe
from frappe import _

from zoho_ewaybill.api.zoho_client import ZohoBooksClient


# Zoho Books invoice → Sales Invoice field mapping.
# Keys are Zoho field names; values are Sales Invoice attribute names.
_HEADER_MAP = {
    "customer_name": "customer_name",
    "date": "posting_date",
    "due_date": "due_date",
    "currency_code": "currency",
    "exchange_rate": "conversion_rate",
    "reference_number": "po_no",
    "notes": "remarks",
}


def _map_invoice_to_si(si, zoho_invoice):
    """Map a Zoho invoice (dict) onto the in-memory Sales Invoice `si`.

    Header fields: uses _HEADER_MAP. Skips a field if the Zoho value is falsy.
    The SI's `company` is set from Global Defaults (Zoho carries no company).

    Items: replaces si.items with rows derived from zoho_invoice["line_items"].
    Each Zoho line is mapped to an SI item row if its `item_id` (or `sku` /
    `name`) exists as an Item in ERPNext; otherwise the line is logged via
    `frappe.log_error` and skipped. We do NOT auto-create Items.
    """
    for src, dst in _HEADER_MAP.items():
        value = zoho_invoice.get(src)
        if value not in (None, ""):
            setattr(si, dst, value)

    default_company = frappe.db.get_single_value("Global Defaults", "default_company")
    if default_company and not si.get("company"):
        si.company = default_company

    line_items = zoho_invoice.get("line_items") or []
    if not line_items:
        frappe.throw(
            _("Zoho invoice {0} has no line_items to map").format(
                zoho_invoice.get("invoice_id", "<unknown>")
            ),
            frappe.ValidationError,
        )

    si.set("items", [])
    skipped = []
    for line in line_items:
        item_code = line.get("item_id") or line.get("sku") or line.get("name")
        if not item_code:
            skipped.append({"reason": "no_item_code", "line": line})
            continue
        if not frappe.db.exists("Item", item_code):
            skipped.append({"reason": "item_not_found", "item_code": item_code})
            continue

        qty = flt(line.get("quantity") or 1)
        rate = flt(line.get("rate") or 0)
        amount = flt(line.get("line_item_total") or line.get("total") or (qty * rate))

        si.append(
            "items",
            {
                "item_code": item_code,
                "item_name": line.get("name") or line.get("description") or item_code,
                "qty": qty,
                "rate": rate,
                "amount": amount,
            },
        )

    if skipped:
        frappe.log_error(
            title="Zoho invoice mapping: skipped lines",
            message=frappe.as_json(
                {
                    "zoho_invoice_id": zoho_invoice.get("invoice_id"),
                    "sales_invoice": si.name,
                    "skipped": skipped,
                }
            ),
        )


def flt(value, default=0.0):
    """Tiny float coercion (avoid importing frappe.utils at module top for tests)."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


@frappe.whitelist()
def fetch_and_generate_ewaybill(sales_invoice_name):
    """Fetch Zoho invoice, map onto Sales Invoice, save, generate e-way bill.

    Returns a dict with `e_waybill_number` (or None) and `e_waybill_pdf_url`.

    Raises:
        frappe.ValidationError: if zoho_invoice_id is missing, the Zoho call fails,
            no lines can be mapped, mapping produces no items, or the e-way bill
            generation fails (because we pass `throw=True` to India Compliance).
    """
    if not sales_invoice_name:
        frappe.throw(_("sales_invoice_name is required"), frappe.ValidationError)

    si = frappe.get_doc("Sales Invoice", sales_invoice_name)

    zoho_invoice_id = si.get("zoho_invoice_id")
    if not zoho_invoice_id:
        frappe.throw(
            _("Zoho Invoice ID is not set on Sales Invoice {0}").format(
                sales_invoice_name
            ),
            frappe.ValidationError,
        )

    if si.docstatus and si.docstatus > 0:
        frappe.throw(
            _("Sales Invoice {0} is already submitted; cannot re-fetch").format(
                sales_invoice_name
            ),
            frappe.ValidationError,
        )

    # 1. Fetch from Zoho
    client = ZohoBooksClient()
    zoho_invoice = client.get_invoice(zoho_invoice_id)

    # 2. Map onto Sales Invoice
    _map_invoice_to_si(si, zoho_invoice)

    if not si.get("items"):
        frappe.throw(
            _("No items could be mapped from Zoho invoice {0}; check Item codes").format(
                zoho_invoice_id
            ),
            frappe.ValidationError,
        )

    # 3. Save mapped SI
    si.save(ignore_permissions=True)
    frappe.db.commit()

    # 4. Generate e-way bill via India Compliance
    from india_compliance.gst_india.utils.e_waybill import _generate_e_waybill

    _generate_e_waybill(si, throw=True, force=True)

    # 5. Persist e-way bill number/JSON/PDF link
    #    India Compliance writes these onto the doc as custom fields:
    #    `ewaybill_number` and `e_waybill_data` (JSON string). After generation,
    #    a File attachment is also created — we surface its URL.
    ewb_number = si.get("ewaybill")
    ewb_data = si.get("e_waybill_status")

    ewb_pdf_url = _find_ewaybill_pdf_url(si)

    # Re-fetch the doc so the cached `ewaybill_number` is current.
    si.reload()
    if ewb_pdf_url:
        si.db_set("e_waybill_pdf_attachment", ewb_pdf_url, update_modified=False)
        frappe.db.commit()

    return {
        "e_waybill_number": ewb_number,
        "e_waybill_data": ewb_data,
        "e_waybill_pdf_url": ewb_pdf_url,
    }


def _find_ewaybill_pdf_url(si):
    """Find the e-way bill PDF File attached to this Sales Invoice.

    India Compliance's _generate_e_waybill attaches a PDF as a File doc with
    attached_to_doctype="Sales Invoice" and attached_to_name=<name>. We pick
    the most recent PDF. Returns None if none found.
    """
    files = frappe.get_all(
        "File",
        filters={
            "attached_to_doctype": "Sales Invoice",
            "attached_to_name": si.name,
            "file_type": "pdf",
        },
        fields=["file_url", "creation"],
        order_by="creation desc",
        limit=1,
    )
    return files[0].file_url if files else None


@frappe.whitelist()
def get_ewaybill_pdf_url(sales_invoice_name):
    """Public endpoint used by the Sales Invoice form's Print E-Way Bill button.

    Returns the most recent PDF attached to the given Sales Invoice, or
    an empty string if none is found.
    """
    if not sales_invoice_name:
        return ""
    try:
        si = frappe.get_doc("Sales Invoice", sales_invoice_name)
    except frappe.DoesNotExistError:
        return ""
    url = _find_ewaybill_pdf_url(si)
    return url or ""
