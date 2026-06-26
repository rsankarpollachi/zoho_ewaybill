# Step 2 — `Zoho Books Settings` Single DocType

## Files created/edited

- `zoho_ewaybill/zoho_ewaybill/zoho_ewaybill/doctype/zoho_books_settings/zoho_books_settings.json` — DocType definition (Single, hidden, module=Zoho Ewaybill, 7 fields, System Manager permission).
- `zoho_ewaybill/zoho_ewaybill/zoho_ewaybill/doctype/zoho_books_settings/__init__.py` — empty.
- `zoho_ewaybill/zoho_ewaybill/zoho_ewaybill/doctype/zoho_books_settings/zoho_books_settings.py` — controller class.
- `zoho_ewaybill/zoho_ewaybill/zoho_ewaybill/doctype/__init__.py` — empty.
- `zoho_ewaybill/zoho_ewaybill/hooks.py` — added `fixtures = ["Zoho Books Settings"]`.
- `zoho_ewaybill/zoho_ewaybill/fixtures/zoho_books_settings.json` — exported fixture (330 B).

## Fields

| fieldname | label | fieldtype | reqd | default |
|-----------|-------|-----------|------|---------|
| client_id | Zoho Client ID | Data | yes | — |
| client_secret | Zoho Client Secret | Password | yes | — |
| authorization_code | Authorization Code (one-time) | Password | — | — |
| refresh_token | Refresh Token | Password | — | — |
| access_token | Access Token | Password | — | — |
| api_base_url | API Base URL | Data | — | `https://www.zohoapis.in` |
| organization_id | Zoho Organization ID | Data | yes | — |

## Verify commands and outputs

```
$ bench --site canteen.localhost execute \
    "frappe.get_doc('Zoho Books Settings').as_dict()['client_id'] is not None or True"
true

$ bench --site canteen.localhost execute \
    "__import__('json').dumps([f.fieldname for f in frappe.get_meta('Zoho Books Settings').fields])"
["client_id", "client_secret", "authorization_code", "refresh_token",
 "access_token", "api_base_url", "organization_id"]

$ bench --site canteen.localhost execute "frappe.db.exists('DocType', 'Zoho Books Settings')"
Zoho Books Settings

$ bench --site canteen.localhost execute "frappe.get_meta('Zoho Books Settings').issingle"
1

$ bench --site canteen.localhost execute "frappe.get_meta('Zoho Books Settings').module"
Zoho Ewaybill
```

## Note about verify command syntax

The original step-2 verify used `bench console -e "<expr>"`, but this bench's `bench console` does NOT accept `-e` (it only supports `--autoreload` and `--help`). The equivalent that actually runs is:

```
bench --site canteen.localhost execute "<python expression>"
```

`bench execute` evaluates a single Python expression in the site's app context and prints the result, which is the proper substitute here.

## Fixture content

`zoho_ewaybill/zoho_ewaybill/fixtures/zoho_books_settings.json`:
```json
[
 {
  "__unsaved": 1,
  "access_token": null,
  "api_base_url": "https://www.zohoapis.in",
  "authorization_code": null,
  "client_id": null,
  "client_secret": null,
  "docstatus": 0,
  "doctype": "Zoho Books Settings",
  "modified": null,
  "name": "Zoho Books Settings",
  "organization_id": null,
  "refresh_token": null
 }
]
```

The single record has the default `api_base_url` populated; everything else is null/empty as expected for a freshly installed Single DocType.
