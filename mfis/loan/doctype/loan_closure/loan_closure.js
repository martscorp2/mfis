// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Loan Closure', {
	refresh: function(frm) {
        frm.set_value({
            "closure_date": frappe.datetime.get_today()
        })
	},
    loan: function (frm){
        frappe.db.get_doc("Loan Application Plus", frm.doc.loan).then(doc => {
            frm.set_value({
                "principal": doc.principal_outstanding_derived,
                "interest": doc.interest_outstanding_derived,
                "fees": 0,
                "penalties": doc.penalties_outstanding_derived,
            })
        }).then(r => {
            frappe.call("mfis.mfis.doctype.loan_application_plus.loan_application_plus.get_interest_balance_for_closure", {
            "loan": frm.doc.loan
            }).then(r => {
                let values = r.message

                frm.set_value({
                    "interest_to_pay": values,
                })
            })
        }).then(r => {
            frappe.call("mfis.mfis.doctype.loan_application_plus.loan_application_plus.get_balance_for_closure", {
            "loan": frm.doc.loan
            }).then(r => {
                let values = r.message

                frm.set_value({
                    "balance": values,
                })
            })
        })
        // frappe.call("mfis.mfis.doctype.loan_application_plus.loan_application_plus.get_loan_balances", {
        //     "loan": frm.doc.loan
        // }).then(r => {
        //     let values = r.message
        //
        //     frm.set_value({
        //         "principal": values.principal_arrear,
        //         "interest": values.interest_arrear,
        //         "fees": values.fees_arrear,
        //         "penalties": values.penalties_arrear,
        //     })
        // })
    },
});
