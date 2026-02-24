// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Savings To Loan Transfer', {
	refresh: function(frm) {
		frm.set_query("loan", function() {
            return {
                "filters": [
                    ["status", "=", "Running"]
                ]
            };
        });



		frm.cscript.loan = function(doc, cdt, cdn) {
		
			
					frappe.db.get_value("Loan Application Plus", { name: doc.loan }, ['account_number'], function(result2) {
						if (result2) {
							frm.set_value('to_account', result2.account_number);
					
						} else {
							alert("No document found with the specified client name.");
						}
					});
				}

	}
});
