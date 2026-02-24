// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Account Agent', {
	refresh: function(frm) {
		if (frm.doc.first_name !== '') {
                   
            frm.add_custom_button('Create New Savings Account', () => {
                frappe.new_doc("Savings Account",
                    {
                        "client_type": "Account Agent",
                        "client": frm.doc.name,
                    })
            }, 'Open Savings Account')
                   }
	},onload: function(frm) {

        var current_user = frappe.session.user;

        // Fetch the Employee document linked to the current user
        frappe.db.get_value('Employee', { 'user': current_user }, ['name','branch'], function(r) {
            if (r && r.name) {
                // Load the full Employee document
                let user_branch = r.branch;
                
				frm.set_value('branch', user_branch);
                frm.set_df_property('branch', 'read_only', 1);

            }
        });
    }
});
