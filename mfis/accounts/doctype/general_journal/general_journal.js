// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('General Journal', {
	onload: function(frm) {
		var current_user = frappe.session.user;
		frappe.db.get_value('Employee', { 'user': current_user }, 'branch', function(r) {
            if (r && r.branch) {
                let user_branch = r.branch;
                
				frm.set_value('branch', user_branch);
                frm.set_df_property('branch', 'read_only', 1);
                frm.set_query('account', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });
				frm.set_query('loan', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });
				frm.set_query('transaction_type', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });

				frm.set_query('savings_account', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });
            }
        });
	}
});
