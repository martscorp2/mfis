
// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Loan Penalty II', {
	// refresh: function(frm) {

    penalty: function (frm){
        var charge_doc = 'Charge'

        frappe.db.get_value(charge_doc, frm.doc.penalty, ['name', 'amount'])
                .then(r => {
                    let values = r.message;
                    let amount = values.amount

                    frm.set_value({
                            amount: amount
                        })

                    frm.set_df_property('amount', 'read_only', 1);

                })
    },
});
