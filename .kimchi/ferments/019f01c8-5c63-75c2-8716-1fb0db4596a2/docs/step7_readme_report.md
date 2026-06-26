# Step 7 — README.md

## Verify command output

```
$ test -f zoho_ewaybill/README.md && grep -q "Self Client" zoho_ewaybill/README.md && grep -q "india-compliance" zoho_ewaybill/README.md
$ echo $?
0
```

All three required conditions met:
- ✓ File exists (`README.md`, 198 lines / 8.6 KB)
- ✓ Contains "Self Client" (§3 Zoho Self Client setup)
- ✓ Contains "india-compliance" (§1 Prerequisites — `bench get-app` line; §7 Architecture notes)

## README.md contents (top-level structure)

| Section | What it covers |
|---|---|
| Title + intro | One-paragraph elevator pitch |
| §1 Prerequisites | Frappe / ERPNext / **India Compliance ≥ 16.3.2** / Python / Zoho Books |
| §2 Install | `bench get-app` → `bench --site <site> install-app zoho_ewaybill` → `bench --site <site> migrate` → `bench --site <site> list-apps` |
| §3 Zoho Books Settings | All 7 fields documented; Self Client walk-through with regional `api_base_url` table; `bootstrap_zoho_auth` console snippet |
| §4 Usage | Open Sales Invoice → paste Zoho Invoice ID → click button → print; full Zoho→SI field mapping table; curl `/api/method/...` example with response shape |
| §5 Tests | The three `bench run-tests` commands (one per test module) — 27 tests total |
| §6 Troubleshooting | 7 common symptom/fix rows (missing tokens, 401 loop, missing Item, etc.) |
| §7 Architecture notes | ASCII call-graph from button → bootstrap → ZohoBooksClient → India Compliance |
| §8 License | MIT |

## Coverage of the 5 required topics

1. **Install via bench** — §2 (3 commands + verify with `list-apps`)
2. **Zoho Self Client one-time setup** — §3 (steps 1-6, console snippet for `bootstrap_zoho_auth`)
3. **India Compliance prerequisite + version** — §1 (table: `>= 16.3.2`); also re-stated in §2 ("India Compliance must be installed first")
4. **Zoho Books Settings fields** — §3 (full 7-row table)
5. **Usage flow** — §4 (5 numbered steps + field mapping table + curl example)

## Files touched

| Path | Status |
|---|---|
| `zoho_ewaybill/README.md` | Created (overwrote the placeholder from `bench new-app`) |

No `.py` files touched in this step — the Python-validation rule does not apply. The README is markdown only.

## Final repo state

```
zoho_ewaybill/
├── README.md                 ← this step's deliverable (8.6 KB / 198 lines)
├── __init__.py               (1B)
├── hooks.py                  (app-level stub)
├── modules.txt
├── patches.txt
├── pyproject.toml
├── version.txt
└── zoho_ewaybill/
    ├── __init__.py
    ├── hooks.py              ← doctype_js + fixtures + required_apps
    ├── modules.txt
    ├── patches.txt
    ├── config/  public/  templates/  www/
    ├── api/
    │   ├── __init__.py
    │   ├── oauth.py          (3.2K — refresh_access_token, bootstrap_from_authorization_code)
    │   ├── zoho_client.py    (2.6K — ZohoBooksClient)
    │   ├── bootstrap.py      (827B — bootstrap_zoho_auth wrapper)
    │   └── sales_invoice_actions.py  (6.9K — fetch_and_generate_ewaybill, get_ewaybill_pdf_url)
    ├── tests/
    │   ├── __init__.py
    │   ├── test_zoho_client.py        (6.4K — 10 tests)
    │   ├── test_bootstrap.py          (6.0K — 8 tests)
    │   └── test_fetch_and_generate.py (6.9K — 9 tests)
    ├── fixtures/
    │   ├── custom_field.json          (zoho_invoice_id on Sales Invoice)
    │   └── zoho_books_settings.json
    ├── public/
    │   └── js/
    │       └── sales_invoice.js       (2.6K — both custom buttons)
    └── zoho_ewaybill/
        ├── __init__.py
        └── doctype/
            └── zoho_books_settings/
                ├── __init__.py
                ├── zoho_books_settings.json
                └── zoho_books_settings.py
```

## All 8 success criteria addressed

| # | Criterion | Where verified |
|---|---|---|
| 1 | App installed via `bench new-app` + `install-app` + appears in `list-apps` | step 1 report |
| 2 | `Zoho Books Settings` Single DocType with 7 fields | step 2 report |
| 3 | `bootstrap_zoho_auth` exchanges code for tokens; unit-tested | step 5 report (8 tests) |
| 4 | `ZohoBooksClient.get_invoice` happy path / 401 retry / 404 ValidationError | step 4 report (10 tests) |
| 5 | `Zoho Invoice ID` custom field on Sales Invoice | step 3 report |
| 6 | "Fetch from Zoho & Generate E-Way Bill" button → server method (all 6 sub-steps) | step 6 report (9 tests) |
| 7 | "Print E-Way Bill" button opens PDF | step 6 (JS + `get_ewaybill_pdf_url` helper) |
| 8 | README documents install / Self Client / India Compliance / usage flow | **this step** |
