import frappe

def run():
    if not frappe.db.exists("Zoho Books Settings", "Zoho Books Settings"):
        doc = frappe.get_doc({
            "doctype": "Zoho Books Settings",
            "name": "Zoho Books Settings",
            "client_id": "dummy",
            "client_secret": "dummy",
            "organization_id": "dummy"
        })
        doc.insert(ignore_permissions=True)

if __name__ == "__main__":
    frappe.connect()
    run()
    frappe.db.commit()
