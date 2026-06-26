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
