// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Bank Transfer', {
	// refresh: function(frm) {

	// }
    onload: function (frm){
        frm.set_query("float_request", function (){
            return {
                "filters": [
                    ["status", "IN", ["Approved"]],
                    ["docstatus", "IN", ["1"]]
                ]
            }
        })
    },
    float_request: function (frm){
        frappe.db.get_value("Float Request", frm.doc.float_request, ['amount', 'account', 'requested_by'])
            .then(r => {
                let values = r.message;
                let amount = values.amount;
                let account = values.account;
                let requested_by = values.requested_by

                frm.set_value({
                    amount: amount,
                    to_account: account,
                    received_by: requested_by
                })

                frm.set_df_property('amount', 'read_only', 1);
                frm.set_df_property('to_account', 'read_only', 1);
                frm.set_df_property('received_by', 'read_only', 1);
            })
    }
});
