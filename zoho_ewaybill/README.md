# Zoho Ewaybill

Fetch invoice details from Zoho Books into an ERPNext **Sales Invoice**, then generate an **e-way bill** via the [India Compliance](https://github.com/resilient-tech/india-compliance) app (Resilient Tech) — all behind one button.

- **Match**: a new `Zoho Invoice ID` custom field on Sales Invoice.
- **Auth**: Zoho Self Client OAuth (`refresh_token` stored in `Zoho Books Settings`, access token auto-refreshed on 401).
- **E-way bill**: invoked through India Compliance's `_generate_e_waybill` (GSP wrapped by India Compliance's `GST Settings`).
- **Print**: re-uses the PDF that India Compliance attaches to the Sales Invoice.

---

## 1. Prerequisites

| Component | Version | Notes |
|---|---|---|
| Frappe | v14 / v15 / v16 | any version the bench is on |
| ERPNext | matching | `Sales Invoice` doctype |
| **India Compliance** | **>= 16.3.2** | required — `india-compliance` from `india-compliance` bench app; must be installed and configured (GST Settings + GSP credentials) BEFORE you install this app |
| Python | >= 3.10 | |
| A Zoho Books account | one organization | we read invoices from one org per site |

India Compliance must be installed first so that `required_apps = ["frappe", "erpnext", "india_compliance"]` in `hooks.py` resolves cleanly on `bench migrate`.

## 2. Install

From your bench root:

```bash
cd ~/frappe-bench

# Get the app
bench get-app zoho_ewaybill <git-url>      # or: bench get-app zoho_ewaybill https://github.com/<you>/zoho_ewaybill.git

# Install on a site
bench --site <your-site> install-app zoho_ewaybill

# Migrate to create the Zoho Books Settings single doctype and add the Zoho Invoice ID custom field
bench --site <your-site> migrate
```

Verify it shows up:

```bash
bench --site <your-site> list-apps | grep zoho_ewaybill
```

Open Sales Invoice in the desk and confirm the **Zoho Invoice ID** field appears in the header (read-only after submit).

## 3. Zoho Books Settings

The app ships a hidden Single DocType called **Zoho Books Settings**. You populate it once.

| Field | Type | Description |
|---|---|---|
| `client_id` | Data | Zoho API client ID |
| `client_secret` | Password | Zoho API client secret |
| `authorization_code` | Data | Self-Client one-time code (see below) |
| `refresh_token` | Data | Issued by the bootstrap; auto-used for access-token refresh |
| `access_token` | Data | Issued/rotated by the app — you don't normally touch this |
| `api_base_url` | Data | e.g. `https://www.zohoapis.in` (India). Default populated by fixture. |
| `organization_id` | Data | Your Zoho Books Organization ID |

You can edit it from the desk search bar (`Zoho Books Settings`) — even though it's hidden from the module, the form is reachable by name.

### One-time Zoho Self Client setup

1. Sign in to <https://api-console.zoho.in/> (use `.com` / `.eu` / `.com.au` for other regions — match your data centre).
2. **Add Client → Self Client**. Scopes: `ZohoBooks.invoices.READ` (and `ZohoBooks.fullaccess.all` if you want to be safe).
3. Copy the **Client ID** and **Client Secret** into `Zoho Books Settings.client_id` and `client_secret`.
4. Set `api_base_url` to your regional Zoho Books API host:
   - `.in` → `https://www.zohoapis.in`
   - `.com` → `https://www.zohoapis.com`
   - `.eu` → `https://www.zohoapis.eu`
   - `.com.au` → `https://www.zohoapis.com.au`
5. Set `organization_id` (find it under Zoho Books → Settings → Organization Profile, or via the API).
6. On the Self Client page, generate a **code**. Zoho gives you a long string like `1000.abcdef....` valid for a few minutes. Copy it.

### Run the one-time bootstrap

From the bench console:

```bash
bench --site <your-site> console
```

```python
from zoho_ewaybill.api.bootstrap import bootstrap_zoho_auth
bootstrap_zoho_auth("1000.<paste-the-code-here>")
```

On success this persists `refresh_token`, `access_token`, and `authorization_code` into Zoho Books Settings. The `refresh_token` is long-lived; you only re-run this if it gets revoked.

## 4. Usage

1. Open (or create) a **Sales Invoice** in **Draft**.
2. Paste the Zoho Books invoice number into the **Zoho Invoice ID** field, e.g. `INV-000123`.
   - The Item codes in your Zoho invoice must already exist in the ERPNext **Item** master — lines with unknown item codes are skipped (and logged to the Error Log).
3. Click **Zoho E-Way Bill → Fetch from Zoho & Generate E-Way Bill** (primary button in the form header).
   - The app calls Zoho, maps header + line items onto the SI, saves it, then triggers India Compliance's `_generate_e_waybill(doc, throw=True, force=True)`.
   - On success you'll see a green toast with the e-way bill number; the form reloads with `ewaybill`, `e_waybill_status`, and `e_waybill_pdf_attachment` populated.
4. Click **Zoho E-Way Bill → Print E-Way Bill** to open the PDF that India Compliance attached.

### What gets mapped

| Zoho Books | Sales Invoice |
|---|---|
| `customer_name` | `customer_name` |
| `date` | `posting_date` |
| `due_date` | `due_date` |
| `currency_code` | `currency` |
| `exchange_rate` | `conversion_rate` |
| `reference_number` | `po_no` |
| `notes` | `remarks` |
| (always) | `company` ← from **Global Defaults → Default Company** |
| `line_items[i].item_id` (fallback `sku` / `name`) | `items.item_code` |
| `line_items[i].quantity` | `items.qty` |
| `line_items[i].rate` | `items.rate` |
| `line_items[i].line_item_total` | `items.amount` |

Sync scope v1: header + line items. Custom fields on either side are **not** synced.

### Server method (for curl / scripts)

```bash
curl -X POST \
  -H "Authorization: Bearer <api-key>:<api-secret>" \
  -H "Content-Type: application/json" \
  -d '{"sales_invoice_name": "SINV-26-00042"}' \
  http://<your-site>:<port>/api/method/zoho_ewaybill.api.sales_invoice_actions.fetch_and_generate_ewaybill
```

Returns:

```json
{
  "message": {
    "e_waybill_number": "EWB-...",
    "e_waybill_data": "{...}",
    "e_waybill_pdf_url": "/files/E-Waybill_...pdf"
  }
}
```

## 5. Tests

```bash
cd ~/frappe-bench

bench --site <your-site> run-tests --app zoho_ewaybill \
  --module zoho_ewaybill.tests.test_zoho_client

bench --site <your-site> run-tests --app zoho_ewaybill \
  --module zoho_ewaybill.tests.test_bootstrap

bench --site <your-site> run-tests --app zoho_ewaybill \
  --module zoho_ewaybill.tests.test_fetch_and_generate
```

All HTTP calls (Zoho) and the India Compliance e-way bill generator are mocked — no network, no real India Compliance call, no test fixtures beyond ERPNext's built-in `_Test Customer` / `_Test Item` / `_Test Company`.

27 tests across 3 modules, all green at the time of writing.

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| "No access_token set on Zoho Books Settings; complete the Zoho auth bootstrap first" | Re-run `bootstrap_zoho_auth(<code>)` from §3. |
| "Zoho invoice INV-XYZ not found" | Check the ID matches the Zoho Books invoice number exactly (case-sensitive). |
| "Zoho API error (HTTP 401)" that keeps recurring | Your refresh_token is invalid or revoked; re-bootstrap with a fresh Self-Client code. |
| Item code from Zoho is not in ERPNext | Create the Item in ERPNext first with matching `item_code`; the line will be picked up on the next fetch. Skipped lines are logged under Error Log → "Zoho invoice mapping: skipped lines". |
| "No items could be mapped from Zoho invoice …" | Every Zoho line was skipped. See the Error Log. |
| India Compliance throws on `_generate_e_waybill` | Verify GST Settings → GSP credentials are configured and the SI has valid GSTIN / place of supply / HSN data — that's India Compliance's contract. |
| Print E-Way Bill button is hidden | The SI doesn't have `ewaybill` set yet — run the fetch first, OR the field is read-only after Submit and the SI was opened in Submitted state. |

## 7. Architecture notes

```
Sales Invoice form
  └─ [Fetch from Zoho & Generate E-Way Bill]   (public/js/sales_invoice.js)
       └─ frappe.call → zoho_ewaybill.api.sales_invoice_actions.fetch_and_generate_ewaybill
            ├─ ZohoBooksClient.get_invoice(id)        (api/zoho_client.py)
            │     ├─ 200 → return invoice dict
            │     ├─ 401 → refresh_access_token()     (api/oauth.py)
            │     │       └─ retry once
            │     └─ 404 → frappe.ValidationError
            ├─ _map_invoice_to_si(si, zoho_invoice)   (api/sales_invoice_actions.py)
            ├─ si.save(); frappe.db.commit()
            ├─ india_compliance.gst_india.utils.e_waybill._generate_e_waybill(si, throw=True, force=True)
            └─ persist e_waybill_pdf_attachment from latest PDF File attached to SI

Sales Invoice form (after fetch)
  └─ [Print E-Way Bill]
       └─ window.open(frm.doc.e_waybill_pdf_attachment)  // fallback: get_ewaybill_pdf_url
```

## 8. License

MIT — same as the parent project.
