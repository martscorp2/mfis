// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Savings Account Transfer', {
	onload: function(frm) {

       
        var current_user = frappe.session.user;
		frappe.db.get_value('Employee', { 'user': current_user }, ['branch','name'], function(r) {
            if (r && r.branch) {
                let user_branch = r.branch;
				frm.set_value('created_by', r.name);
				frm.set_value('received_by', r.name);
          
				frm.set_value('branch', user_branch);
                frm.set_df_property('branch', 'read_only', 1);
                frm.set_query('from_account', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });

                frm.set_query('to_account', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });


                frm.set_query('created_by', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });

                frm.set_query('received_by', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });

            } });

            setInterval(function() {
                if (!frm.doc.amount) {  // Check if amount is empty
                    frm.set_value('posting_date', frappe.datetime.now_datetime()); // Update with current date & time
                    frm.refresh_field('posting_date'); // Ensure UI updates
                }
            }, 1000); // 1000ms = 1 second

	}
});
