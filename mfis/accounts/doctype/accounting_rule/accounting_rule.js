// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Accounting Rule', {
	onload: function (frm){
        frm.set_query('account', 'accounts', () => {
            return {
                 "filters": [
                     ["branch", "=", frm.doc.branch],
                     ["is_group", "=", 0],
                 ],
             }
        })

        frm.set_query('saving_charge', () => {
            return {
                 "filters": [
                     ["savings_product", "=", frm.doc.saving_product]
                 ]
             }
        })

        frm.set_query('loan_charge', () => {
            return {
                 "filters": [
                     ["loan_product", "=", frm.doc.loan_product]
                 ]
             }
        })

        frm.set_query('inter_branch_account', () => {
            return {
                 "filters": [
                     ["branch", "=", frm.doc.branch],
                     ["is_group", "=", 0],
                     ["inter_branch_account", "=", 1]
                 ]
             }
        })


    }

});

