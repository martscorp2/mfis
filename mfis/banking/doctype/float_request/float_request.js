// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Float Request', {
	refresh: function(frm) {
        if (frm.doc.status == "Approved" && frm.doc.is_completed == '0')
        {
            frm.add_custom_button("Complete", () => {
                frappe.new_doc("Bank Transfer", {
                    "float_request": frm.doc.name
                })
            })
        }
	}
});
