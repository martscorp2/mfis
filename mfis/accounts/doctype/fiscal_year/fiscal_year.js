// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Fiscal Year', {
	onload: function(frm) {
		if(frm.doc.__islocal) {
			frm.set_value("year_start_date",
				frappe.datetime.add_days(frappe.defaults.get_default("year_end_date"), 1));
		}
	},
	refresh: function (frm) {

		if(!frm.is_new()){

			frm.add_custom_button('Close Fiscal Year', () => {
				frappe.confirm(
					'Are you sure you want to close the Fiscal Year ?',
					function(){
						frappe.call({
							method: "mfis.accounts.doctype.accounting_period.accounting_period.mark_fiscal_year_closed",
							args: {
								doc: frm.doc.name
							},
							freeze: true,
							freeze_message: "closing Year "+frm.doc.name+"...",
							callback: function (r){
								frappe.msgprint({
									title: __('Notification'),
									indicator: 'green',
									message: __('Fiscal Year closed')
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

		if (!frm.doc.__islocal && (frm.doc.name != frappe.sys_defaults.fiscal_year)) {
			frm.add_custom_button(__("Set as Default"), () => frm.events.set_as_default(frm));
			frm.set_intro(__("To set this Fiscal Year as Default, click on 'Set as Default'"));
		} else {
			frm.set_intro("");
		}
	},
	set_as_default: function(frm) {
		return frm.call('set_as_default');
	},
	year_start_date: function(frm) {
		if (!frm.doc.is_short_year) {
			let year_end_date =
				frappe.datetime.add_days(frappe.datetime.add_months(frm.doc.year_start_date, 12), -1);
			frm.set_value("year_end_date", year_end_date);
		}
	},
});
