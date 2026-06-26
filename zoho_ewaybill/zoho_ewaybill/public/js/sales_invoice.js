/* eslint-disable */
frappe.ui.form.on('Sales Invoice', {
    refresh: function(frm) {
        if (!frm.is_new() && frm.doc.docstatus === 0) {
            frm.add_custom_button(
                __('Fetch from Zoho & Generate E-Way Bill'),
                function() {
                    frm.call({
                        method: 'zoho_ewaybill.api.sales_invoice_actions.fetch_and_generate_ewaybill',
                        args: { sales_invoice_name: frm.doc.name },
                        btn: frm.custom_buttons[__('Fetch from Zoho & Generate E-Way Bill')],
                        callback: function(r) {
                            if (r.message) {
                                const ewb = r.message.e_waybill_number;
                                if (ewb) {
                                    frappe.show_alert({
                                        message: __('E-Way Bill generated: ') + ewb,
                                        indicator: 'green'
                                    });
                                    frm.reload_doc();
                                } else {
                                    frappe.show_alert({
                                        message: __('Fetched from Zoho but no e-way bill number returned'),
                                        indicator: 'orange'
                                    });
                                    frm.reload_doc();
                                }
                            }
                        }
                    });
                },
                __('Zoho E-Way Bill')
            ).addClass('btn-primary');
        }

        if (frm.doc.ewaybill) {
            frm.add_custom_button(
                __('Print E-Way Bill'),
                function() {
                    const pdf_url = frm.doc.e_waybill_pdf_attachment;
                    if (pdf_url) {
                        window.open(pdf_url, '_blank');
                    } else {
                        frappe.call({
                            method: 'zoho_ewaybill.api.sales_invoice_actions.get_ewaybill_pdf_url',
                            args: { sales_invoice_name: frm.doc.name },
                            callback: function(r) {
                                if (r.message) {
                                    window.open(r.message, '_blank');
                                } else {
                                    frappe.msgprint(__('No e-way bill PDF is attached yet.'));
                                }
                            }
                        });
                    }
                },
                __('Zoho E-Way Bill')
            );
        }
    }
});
