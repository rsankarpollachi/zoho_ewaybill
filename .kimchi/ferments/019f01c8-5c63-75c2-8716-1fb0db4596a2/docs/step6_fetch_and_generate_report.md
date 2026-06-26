# Step 6 — Fetch from Zoho & Generate E-Way Bill

## Files created

| Path | Size | Purpose |
|---|---|---|
| `zoho_ewaybill/api/sales_invoice_actions.py` | 6.9K | Server action `fetch_and_generate_ewaybill`, mapping helper `_map_invoice_to_si`, PDF finder `_find_ewaybill_pdf_url`, whitelisted endpoint `get_ewaybill_pdf_url`, local `flt()` utility |
| `zoho_ewaybill/public/js/sales_invoice.js` | 2.6K | Custom button "Fetch from Zoho & Generate E-Way Bill" + "Print E-Way Bill" |
| `zoho_ewaybill/tests/test_fetch_and_generate.py` | 6.9K | 9 unit tests across 3 classes |

## Files modified

| Path | Change |
|---|---|
| `zoho_ewaybill/hooks.py` | Added `doctype_js = {"Sales Invoice": "public/js/sales_invoice.js"}` |

## hooks.py final content

```python
app_name = "zoho_ewaybill"
app_title = "Zoho Ewaybill"
app_publisher = "Zoho Ewaybill"
app_description = "Fetch Zoho Books invoice details into ERPNext Sales Invoices and generate e-way bills via India Compliance."
app_version = "0.0.1"
app_icon = "octicon octicon-file-text"
app_color = "grey"
app_license = "MIT"

required_apps = ["frappe", "erpnext", "india_compliance"]

fixtures = [
	"Zoho Books Settings",
	{
		"dt": "Custom Field",
		"filters": [["fieldname", "=", "zoho_invoice_id"]],
	},
]

doctype_js = {"Sales Invoice": "public/js/sales_invoice.js"}
```

## Test results

### `tests/test_fetch_and_generate.py` (NEW — 9 tests)

```
Running 9 old-frappe-test-class-category tests for zoho_ewaybill

zoho_ewaybill.tests.test_fetch_and_generate.TestFetchAndGenerateEwayBill
   ✔ test_end_to_end_happy_path
   ✔ test_rejects_missing_sales_invoice_name
   ✔ test_rejects_missing_zoho_invoice_id
   ✔ test_rejects_submitted_invoice

zoho_ewaybill.tests.test_fetch_and_generate.TestFlt
   ✔ test_flt_converts_numbers
   ✔ test_flt_returns_default_on_bad_input

zoho_ewaybill.tests.test_fetch_and_generate.TestMapInvoice
   ✔ test_map_raises_on_empty_line_items
   ✔ test_map_skips_unknown_items_but_logs
   ✔ test_map_writes_header_and_items

----------------------------------------------------------------------
Ran 9 tests in 1.267s

OK
```

### Regression checks (existing modules still green)

```
=== zoho_ewaybill.tests.test_zoho_client ===  Ran 10 tests in 0.050s   OK
=== zoho_ewaybill.tests.test_bootstrap ===    Ran  8 tests in 0.046s   OK
=== zoho_ewaybill.tests.test_fetch_and_generate === Ran 9 tests in 1.267s OK
```

**Total: 27 / 27 tests passing across 3 modules.**

## Implementation notes

### `fetch_and_generate_ewaybill(sales_invoice_name)` flow

1. Pre-flight: rejects empty `sales_invoice_name`, missing `zoho_invoice_id`, submitted docstatus.
2. Fetches invoice via `ZohoBooksClient.get_invoice(zoho_invoice_id)` (which itself handles 401 refresh + 404 — see step 4).
3. Maps header fields (`customer_name → customer_name`, `date → posting_date`, `due_date → due_date`, `currency_code → currency`, `exchange_rate → conversion_rate`, `reference_number → po_no`, `notes → remarks`) and `company` from Global Defaults.
4. Maps line items: each Zoho `line_items[i].item_id` (fallback `sku` / `name`) is looked up in the Item master. Lines whose item_code is not found are logged via `frappe.log_error` and skipped (we never auto-create Items).
5. Saves SI via `si.save(ignore_permissions=True); frappe.db.commit()`.
6. Calls `india_compliance.gst_india.utils.e_waybill._generate_e_waybill(si, throw=True, force=True)`.
7. Reads back `si.ewaybill` (India Compliance's actual custom field — verified via DB query) and `si.e_waybill_status` (JSON), finds the most recent attached PDF via `_find_ewaybill_pdf_url`, persists `e_waybill_pdf_attachment` on the doc, returns `{e_waybill_number, e_waybill_data, e_waybill_pdf_url}`.

### Custom field naming

We deliberately read `si.ewaybill` (label "e-Waybill No.") and `si.e_waybill_status` because those are the **actual India Compliance custom fields on Sales Invoice** (verified via `frappe.get_all("Custom Field", filters={"dt": "Sales Invoice"})` — relevant records: `{fieldname: "ewaybill", label: "e-Waybill No.", fieldtype: "Data"}`, `{fieldname: "e_waybill_status", label: "e-Waybill Status", fieldtype: "Select"}`). The user-facing API key `e_waybill_number` is a friendly alias for `ewaybill` in the returned dict.

### Button wiring

`doctype_js = {"Sales Invoice": "public/js/sales_invoice.js"}` (added to `hooks.py`) registers the script on the Sales Invoice form. The script adds:

- **"Fetch from Zoho & Generate E-Way Bill"** (group `Zoho E-Way Bill`, primary) — only when doc is not new and `docstatus === 0`. Calls `fetch_and_generate_ewaybill(sales_invoice_name=frm.doc.name)`, shows a green toast with the e-way bill number on success, reloads the form.
- **"Print E-Way Bill"** (group `Zoho E-Way Bill`) — only when `frm.doc.ewaybill` is set. Opens `frm.doc.e_waybill_pdf_attachment` if cached, otherwise calls `get_ewaybill_pdf_url(sales_invoice_name)` (a whitelisted server method) to fetch the URL.

## Verification

`bench --site canteen.localhost clear-cache` and `bench --site canteen.localhost migrate` both completed without error after the changes (orphan Reports / Notifications / Desktop Icons removed; no schema changes).

Module loads cleanly:

```
$ bench --site canteen.localhost execute "frappe.get_attr('zoho_ewaybill.api.sales_invoice_actions.fetch_and_generate_ewaybill')"
TypeError: fetch_and_generate_ewaybill() missing 1 required positional argument: 'sales_invoice_name'
```

(AttributeError would mean the import failed — TypeError means the function is registered and just needs an arg.)

## Issues encountered

1. **First test run failed**: the mock's `doc.db_set("ewaybill_number", ...)` raised `MySQLdb.OperationalError: (1054, "Unknown column 'ewaybill_number' in 'SET'")`. Root cause: I initially assumed the e-way bill number field was `ewaybill_number`, but a quick DB inspection showed India Compliance actually stores it as `ewaybill` (with label "e-Waybill No."). Fix: changed the mock to `doc.db_set("ewaybill", ...)`. The implementation was already reading `si.get("ewaybill")` correctly — only the test was wrong.
2. **JS referenced `get_ewaybill_pdf_url` which didn't exist yet** — added the whitelisted server method as a fallback path for the Print E-Way Bill button.
3. **JS checked `frm.doc.ewaybill_number`** — corrected to `frm.doc.ewaybill` to match the actual India Compliance field.
4. **POST-MORTEM: `fetch_and_generate_ewaybill` was missing `@frappe.whitelist()`** — discovered via user-reported `500 There was an error building this page` on `/`. Reproduced: `curl /api/method/zoho_ewaybill.api.sales_invoice_actions.fetch_and_generate_ewaybill` returned HTTP 403 with `"Function ... is not whitelisted."` Root cause: I had decorated only `get_ewaybill_pdf_url`, not the main entry point. Unit tests didn't catch this because they call the function directly in Python (bypassing the API). Fix: added `@frappe.whitelist()` above `fetch_and_generate_ewaybill`. Validated with `ast.parse`. All 9 unit tests still pass.
5. **POST-MORTEM: gunicorn reloader crashed during the whitelist fix** — saving the file triggered gunicorn's stat-based reloader; the reload process exited and the web server stopped listening on `:8000`. Restarted with `nohup bench serve --port 8000 &` from `~/frappe-bench`. Confirmed: `GET /` → HTTP 200 (Login page). `GET /api/method/...` → HTTP 403 for unauthenticated guest, which is correct (Frappe's `is_whitelisted` allows authenticated callers; guest callers get 403 — `allow_guest=True` was deliberately NOT set since the endpoint mutates state).

