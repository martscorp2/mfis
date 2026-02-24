// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Accounting Period', {
	refresh: function (frm){
		if(!frm.is_new()){
			frm.add_custom_button('Close Day', () => {
				frappe.confirm(
					'Are you sure you want to close this day?',
					function(){
						frappe.call({
							method: "mfis.accounts.doctype.accounting_period.accounting_period.mark_day_closed",
							args: {
								doc: frm.doc.name
							},
							freeze: true,
							freeze_message: "Closing Day "+frm.doc.name+"...",
							callback: function (r){
								frappe.msgprint({
									title: __('Notification'),
									indicator: 'green',
									message: __('Day closed')
								});
								frm.doc.reload();
							}
						});
					},
					function(){
						// Do nothing if the user cancels
					}
				);
			});

			frm.add_custom_button(__('Fetch Ledger Data'), function() {
				if (!frm.doc.start_date || !frm.doc.end_date) {
					frappe.msgprint(__('Please select both Start Date and End Date.'));
					return;
				}
	
				frappe.call({
					method: 'mfis.accounts.doctype.accounting_period.accounting_period.get_general_ledger_summary',
					args: {
						start_date: frm.doc.start_date,
						end_date: frm.doc.end_date
					},
					callback: function(r) {
						if (r.message) {
							let data = r.message;
							frm.clear_table("closing_daydata");
	
							data.forEach(row => {
								let child = frm.add_child("closing_daydata");
								
								child.employee = row.account;
								child.debit = row.total_debit;
								child.credit = row.total_credit;
								child.balance = row.total_debit - row.total_credit;
							});
	
							frm.refresh_field("closing_daydata");
						}
					}
				});
			});

			
		}
	},
	onload: function(frm) {
		var current_user = frappe.session.user;
		frappe.db.get_value('Employee', { 'user': current_user }, 'branch', function(r) {
            if (r && r.branch) {
                let user_branch = r.branch;
                
				frm.set_value('branch', user_branch);
                frm.set_df_property('branch', 'read_only', 1);
                frm.set_query('month', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });
            }
        });

		if(frm.doc.closed_documents === undefined) {
			frappe.call({
				method: "get_doctypes_for_closing",
				doc:frm.doc,
				callback: function(r) {
					if(r.message) {
						cur_frm.clear_table("closed_documents");
						r.message.forEach(function(element) {
							var c = frm.add_child("closed_documents");
							c.document_type = element.document_type;
							c.closed = element.closed;
						});
						refresh_field("closed_documents");
					}
				}
			});
		}
	}
});
