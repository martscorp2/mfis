// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt
frappe.provide("mfis.loan_product_accounts");
frappe.ui.form.on('Loan Product Accounts', {
	setup: function (frm){
        mfis.loan_product_accounts.setup_queries(frm)
    },
});

mfis.loan_product_accounts.setup_queries = function (frm){
    $.each([
        ["principal_outstanding", {"root_type": "Asset"}],
        ["income_from_interest", {"root_type": "Income"}],
        ["interest_outstanding", {"root_type": "Asset"}],
        ["income_from_fees", {"root_type": "Income"}],
        ["fees_outstanding", {"root_type": "Asset"}],
        ["losses_written_off", {"root_type": "Liability"}],
        ["fund_source", {"root_type": "Asset"}],
        ["loan_account", {"root_type": "Asset"}],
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
		"branch": frm.doc.branch,
		"is_group": 0
	};

	for (var key in v[1]) {
		filters[key] = v[1][key];
	}

	frm.set_query(v[0], "branch_accounts", function() {
		return {
			filters: filters
		}
	});
}