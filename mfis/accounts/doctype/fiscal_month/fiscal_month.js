// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Fiscal Month', {
	refresh: function (frm){
		if(!frm.is_new()){

			frm.add_custom_button('Close Fiscal Month', () => {
				frappe.confirm(
					'Are you sure you want to close the Fiscal Month ?',
					function(){
						frappe.call({
							method: "mfis.accounts.doctype.accounting_period.accounting_period.mark_month_closed",
							args: {
								doc: frm.doc.name
							},
							freeze: true,
							freeze_message: "closing Month "+frm.doc.name+"...",
							callback: function (r){
								frappe.msgprint({
									title: __('Notification'),
									indicator: 'green',
									message: __('Fiscal Month closed')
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

			
		}
	}
});
