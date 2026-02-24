// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Loan Penalty', {
	// refresh: function(frm) {

	// }
    onload: function (frm){
        frm.set_query("loan", function (){
            return {
                "filters": [
                    ["status", "=", "Running"]
                ]
            }
        })

  

        frm.set_query("schedule", function (){
            return {
                "filters": [
                    ["total_due", ">", 0]
                ]
            }
        })
    },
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
