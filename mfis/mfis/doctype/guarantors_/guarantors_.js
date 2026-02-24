// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Guarantors_', {
	refresh: function(frm) {

        if (frm.doc.first_name !== '') {
                   
            // frm.add_custom_button('Create New Savings Account', () => {
            //     frappe.new_doc("Savings Account",
            //         {
            //             "client_type": "Guarantors_",
            //             "client": frm.doc.name,
            //         })
            // }, 'Open Savings Account');
            frm.add_custom_button('Proceed', () => {
                frappe.new_doc("Convert Guarantor To Client",
                    {
                   
                        "clientr": frm.doc.name,
                    })
            }, 'Convert Guarantor To Client')

                   }
	},onload: function(frm) {

        var current_user = frappe.session.user;
		frappe.db.get_value('Employee', { 'user': current_user }, 'branch', function(r) {
            if (r && r.branch) {
                let user_branch = r.branch;
                
				frm.set_value('branch', user_branch);
                frm.set_df_property('branch', 'read_only', 1);
                frm.set_query('staff_id', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });

            } });}
});
