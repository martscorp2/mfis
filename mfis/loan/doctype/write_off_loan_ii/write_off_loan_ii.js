// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

// frappe.ui.form.on("Write Off Loan II", {
// 	refresh(frm) {

// 	},
// });
// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Write Off Loan II', {
    refresh: function(frm) {
        frm.set_query("loan", function() {
            return {
                "filters": [
                    // ["status", "=", "Running"]
                ]
            };
        });
    },

    loan: function(frm) {
       
        frm.trigger('waive_type');
        frm.trigger('waive_type');
        
    },waive_type: function(frm) {
       
		frm.set_value("amount", 0);
		var selectedAccount = frm.doc.loan;
		var selectedAccount2 = frm.doc.waive_type;
		if(selectedAccount){
			if(selectedAccount2=="Interest"){
				frappe.model.with_doc("Loan Application Plus", selectedAccount, function() {
					var savings_account_doc = frappe.model.get_doc("Loan Application Plus", selectedAccount);
					if (savings_account_doc) {
                        var loan_interest = savings_account_doc.loan_interest;
                        var principal = savings_account_doc.principal;
                        var to_int = (loan_interest/100)*principal;

                        var loan_tenure = savings_account_doc.loan_tenure;
                        var dailyRate = (loan_interest/ 100) / 30;
                       var to_int = (dailyRate * principal * loan_tenure);

                        $.ajax({
                            url: `${window.location.origin}/api/method/mfis.clients.getcurrentloandata?loan=${selectedAccount}`,
                            type: 'GET',
                            dataType: 'json',
                            success: function(response) {
                                var data2 = response.message;
                                if (data2.principal) {
                                    
                                    frm.set_value("amount", (to_int - data2.interest)-data2.interest_arreas);
                                } else {
                                    console.error('Empty response data.');
                                }
                            },
                            error: function(xhr, status, error) {
                                console.error('Error fetching data:', error);
                            }
                        });

			
					}
				});
	
			}else if(selectedAccount2=="Principle"){

                frappe.model.with_doc("Loan Application Plus", selectedAccount, function() {
					var savings_account_doc = frappe.model.get_doc("Loan Application Plus", selectedAccount);
					if (savings_account_doc) {
						var loan_interest = savings_account_doc.loan_interest;
						var principal = savings_account_doc.principal;
						var to_int = (loan_interest/100)*principal;

                        $.ajax({
                            url: `${window.location.origin}/api/method/mfis.clients.getcurrentloandata?loan=${selectedAccount}`,
                            type: 'GET',
                            dataType: 'json',
                            success: function(response) {
                                var data2 = response.message;
                                if (data2.principal) {
                                    
                                    frm.set_value("amount", principal - data2.principal);
                                } else {
                                    console.error('Empty response data.');
                                }
                            },
                            error: function(xhr, status, error) {
                                console.error('Error fetching data:', error);
                            }
                        });

			
					}
				});
			}
		}else{
			alert("Select Loan from List  first !");
		}
	     
        
    }

});
