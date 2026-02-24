// Copyright (c) 2022, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Loan Transaction2', {
	refresh: function(frm) {
        if(frm.doc.docstatus > 0) {
			frm.add_custom_button(__('Ledger'), function() {
				frappe.route_options = {
					"voucher_no": frm.doc.name,
					"from_date": moment(frm.doc.created_on).format('YYYY-MM-DD'),
					"to_date": moment(frm.doc.modified).format('YYYY-MM-DD'),
					"branch": frm.doc.branch,
					"group_by": '',
					"show_cancelled_entries": frm.doc.docstatus === 2
				};
				frappe.set_route("query-report", "General Ledger");
			}, __('View'));
		}
		// frm.page.btn_secondary.hide()
	}
});
