# Step 3 — `Zoho Invoice ID` custom field on Sales Invoice

## Files created/edited

- **NEW**: `zoho_ewaybill/zoho_ewaybill/fixtures/custom_field.json` — Custom Field fixture.
- **EDITED**: `zoho_ewaybill/zoho_ewaybill/hooks.py` — `fixtures` extended to a list (kept `"Zoho Books Settings"`, added the filtered Custom Field entry).

## Fixture contents (`zoho_ewaybill/zoho_ewaybill/fixtures/custom_field.json`)

```json
[
 {
  "name": "Sales Invoice-zoho_invoice_id",
  "doctype": "Custom Field",
  "dt": "Sales Invoice",
  "fieldname": "zoho_invoice_id",
  "label": "Zoho Invoice ID",
  "fieldtype": "Data",
  "insert_after": "customer_name",
  "read_only_depends_on": "eval: doc.docstatus == 1",
  "in_list_view": 0,
  "in_standard_filter": 1,
  "in_global_search": 1,
  "no_copy": 1,
  "bold": 0,
  "translatable": 0,
  "unique": 0,
  "depends_on": "",
  "mandatory_depends_on": "",
  "hidden": 0,
  "print_hide": 0,
  "report_hide": 0,
  "allow_on_submit": 0
 }
]
```

## hooks.py change

```python
fixtures = [
	"Zoho Books Settings",
	{
		"dt": "Custom Field",
		"filters": [["fieldname", "=", "zoho_invoice_id"]],
	},
]
```

## Why `read_only_depends_on` (not `read_only`)

`read_only_depends_on: "eval: doc.docstatus == 1"` toggles the field read-only state based on the JS expression — it stays editable while the Sales Invoice is in Draft (`docstatus == 0`) and becomes read-only after Submit (`docstatus == 1`). The `read_only` flag would have made it always read-only, which would break the user workflow of pasting the Zoho Invoice ID before submit.

## Verify command outputs

```
$ bench --site canteen.localhost execute \
    "frappe.get_meta('Sales Invoice').get_field('zoho_invoice_id') is not None"
true

$ bench --site canteen.localhost execute \
    "__import__('json').dumps({'fieldname': frappe.get_meta('Sales Invoice').get_field('zoho_invoice_id').fieldname, 'label': frappe.get_meta('Sales Invoice').get_field('zoho_invoice_id').label, 'fieldtype': frappe.get_meta('Sales Invoice').get_field('zoho_invoice_id').fieldtype, 'read_only_depends_on': frappe.get_meta('Sales Invoice').get_field('zoho_invoice_id').read_only_depends_on})"
{"fieldname": "zoho_invoice_id", "label": "Zoho Invoice ID", "fieldtype": "Data", "read_only_depends_on": "eval: doc.docstatus == 1"}

$ bench --site canteen.localhost execute \
    "'zoho_invoice_id' in [f.fieldname for f in frappe.get_meta('Sales Invoice').fields]"
true
```

The verify command from the step description (`bench console -e "..."`) does not work on this bench (no `-e` option for `bench console`); the equivalent `bench --site ... execute "..."` does, and was used for the checks above.

## Migration

`bench --site canteen.localhost migrate` ran cleanly — no orphan doctypes, no errors. The Custom Field record was created via `sync_fixtures("zoho_ewaybill")` and is now queryable.
