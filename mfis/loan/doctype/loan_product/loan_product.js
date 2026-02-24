// Copyright (c) 2022, Abbey and contributors
// For license information, please see license.txt
frappe.provide("mfis.loan_product");
frappe.provide("mfis.loan_product_accounts");
frappe.provide("mfis.loan_charge_account");

frappe.ui.form.on('Loan Product', {
	refresh: function(frm) {
         mfis.loan_product_accounts.setup_queries(frm)
         mfis.loan_charge_account.setup_queries(frm)
         if (frm.doc.docstatus == 0 && (!frm.doc.product_name || frm.doc.product_name.trim() === "")) {
            autopopulate_child_table(frm);
        }
        
        
	},


});

function autopopulate_child_table(frm) {


    // Define the ranges and charges with swapped min and max
    var charges = [
        { max: 1, min: 10000000, charge: 0.25 }, // 25% of the amount in the range
        { max: 10000001, min: 15000000, charge: 2500000 },
        { max: 15000001, min: 20000000, charge: 3750000 },
        { max: 20000001, min: 25000000, charge: 5000000 },
        { max: 25000001, min: 30000000, charge: 6250000 }
    ];

    // Check if there are any charges to process
    if (charges.length > 0) {
        // Clear the existing rows in the child table
        frm.clear_table('security_deposit_chart');

        // Iterate over each charge and add a new row to the child table
        charges.forEach(function(charge, index) {
            var row = frappe.model.add_child(frm.doc, 'security_deposit_chart');
            row.min = charge.min;
            row.max = charge.max;
            row.securitydeposit = charge.charge;
            
            // Check the checkbox for the first row
            if (index === 0) {
                row.checkd = 1; // Assuming the field is of type 'Check' and expects 1 for checked
            } else {
                row.checkd = 0;
            }
        });

        // Refresh the field to update the form
        frm.refresh_field('security_deposit_chart');
    }
   

    

}

mfis.loan_product_accounts.setup_queries = function (frm){
    $.each([
        ["principal_outstanding", {"root_type": "Asset"}],
        ["income_from_interest", {"root_type": "Income"}],
        ["interest_outstanding", {"root_type": "Asset"}],
        ["income_from_fees", {"root_type": "Income"}],
        ["fees_outstanding", {"root_type": "Asset"}],
        ["losses_written_off", {"root_type": "Liability"}],
        ["fund_source", {"root_type": "Asset"}],
        ["loan_account", {"root_type": "Liability"}],
        ["suspended_income", {"root_type": "Income"}],
        ["income_from_penalties", {"root_type": "Income"}],
        ["penalties_outstanding", {"root_type": "Asset"}],
        ["income_from_recovery", {"root_type": "Income"}],
        ["interest_written_off", {"root_type": "Liability"}],
    ], function (i, v){
        mfis.loan_product_accounts.set_custom_query(frm, v)
    })
}

mfis.loan_product_accounts.set_custom_query = function(frm, v) {
	var filters = {
		"is_group": 0
	};

	for (var key in v[1]) {
		filters[key] = v[1][key];
	}

    frm.fields_dict["branch_accounts"].grid.get_field(v[0]).get_query = function(doc, cdt, cdn) {
			var d = locals[cdt][cdn];

            filters["company"] = frm.doc.company
			return {
				filters: filters
			}
    }
}


mfis.loan_charge_account.setup_queries = function (frm){
    $.each([
        ["income_account", {"root_type": ["in", ["Income", "Liability"]]}],
        ["accounts_receivable", {"root_type": "Asset", "account_type": "Receivable"}],
        // ["inter_branch_account", {"root_type": "Asset"}],
    ], function (i, v){
        mfis.loan_charge_account.set_custom_query(frm, v)
    })
}

mfis.loan_charge_account.set_custom_query = function(frm, v) {
	var filters = {
		"is_group": 0
	};

	for (var key in v[1]) {
		filters[key] = v[1][key];
	}

    frm.fields_dict["product_charges"].grid.get_field(v[0]).get_query = function(doc, cdt, cdn) {
			var d = locals[cdt][cdn];

            filters["company"] = frm.doc.company
			return {
				filters: filters
			}
    }
}

