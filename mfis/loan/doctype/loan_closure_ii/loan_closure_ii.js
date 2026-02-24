// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on("Loan Closure II", {
    refresh: function(frm) {
        // Set loan filter to only show loans with status 'Running'
        frm.set_query("loan", function() {
            return {
                "filters": [
                    // ["status", "=", "Running"]
                ]
            };
        });

        // Set 'created_on' field to today's date in YYYY-MM-DD format
        let today = new Date();
        let formattedDate = today.getFullYear() + '-' + 
            ('0' + (today.getMonth() + 1)).slice(-2) + '-' + 
            ('0' + today.getDate()).slice(-2);
        frm.set_value('created_on', formattedDate);

        // Add custom buttons for loan management
        frm.add_custom_button('Write Off Loan II', () => {
            frappe.new_doc("Write Off Loan II", {"loan": frm.doc.name});
        }, 'Manage');

        frm.add_custom_button('Waive Loan II', () => {
            frappe.new_doc("Waive Loan II", {"loan": frm.doc.name});
        }, 'Manage');

        frm.add_custom_button('Add Penalty', () => {
            frappe.new_doc("Loan Penalty II", {"Loan Application Plus": frm.doc.name});
        }, 'Manage');
    },

    loan: function(frm) {
        frm.trigger('load_loan_data');


     frm.add_custom_button('Reconcile Interest', () => {
    frappe.prompt([
        {
            fieldname: 'amount',
            fieldtype: 'Float',
            label: 'Amount to Reconcile (Interest)',
            reqd: 1
        }
    ], function(values) {
        frappe.call({
            method: "frappe.client.insert",
            args: {
                doc: {
                    doctype: "Loan Transaction2",
                    loan: frm.doc.loan,
                    transaction_type: 5,
                    description: "Interest Reconciliation",
                    amount: values.amount,
                    created_on: frappe.datetime.nowdate()
                }
            },
            callback: function(r) {
                if (!r.exc) {
                    frappe.msgprint("Interest reconciled successfully");
                }
            }
        });
    }, "Reconcile Interest", "Submit");
}, 'OverPay Management');


frm.add_custom_button('Reconcile Principal', () => {
    frappe.prompt([
        {
            fieldname: 'amount',
            fieldtype: 'Float',
            label: 'Amount to Reconcile (Principal)',
            reqd: 1
        }
    ], function(values) {
        frappe.call({
            method: "frappe.client.insert",
            args: {
                doc: {
                    doctype: "Loan Transaction2",
                    loan: frm.doc.loan,
                    transaction_type: 7,
                    description: "Principal Reconciliation",
                    amount: values.amount,
                    created_on: frappe.datetime.nowdate()
                }
            },
            callback: function(r) {
                if (!r.exc) {
                    frappe.msgprint("Principal reconciled successfully");
                }
            }
        });
    }, "Reconcile Principal", "Submit");
}, 'OverPay Management');

    },

    load_loan_data: function(frm) {
        let selectedLoan = frm.doc.loan;
        if (!selectedLoan) {
            frappe.msgprint("Select Loan from List first!");
            return;
        }

        // Show progress
        frappe.show_progress(__('Loading Loan Data'), 0, 1, 'Fetching loan details...');

        // Fetch loan arrears summary
        $.ajax({
            url: `/api/method/mfis.clients.get_loan_arrears_summary_close?loan_id=${selectedLoan}`,
            type: 'GET',
            dataType: 'json',
            success: function(response) {
                let data = response.message;
                if (!data) {
                    frappe.msgprint("No data returned for this loan.");
                    return;
                }

                // Set all arrears-related fields

                // Fetch Loan Application Plus doc for branch, principal, interest, tenure, collateral
                frappe.model.with_doc("Loan Application Plus", selectedLoan, function() {
                    let loan_doc = frappe.model.get_doc("Loan Application Plus", selectedLoan);
                    if (loan_doc) {
                        let loan_data =loan_doc;
                        let total = (((loan_data.collection_fees / 100) / 30) * loan_doc.principal * loan_data.loan_tenure) + (((loan_data.loan_interest / 100) / 30) * loan_doc.principal * loan_data.loan_tenure);

                        frm.set_value("branch", loan_doc.branch || "");
                        frm.set_value("amount", loan_doc.principal || 0);
                        frm.set_value("interests", total || 0);
                        frm.set_value("days_in_arrears", loan_doc.loan_tenure || 0);
                        frm.set_value("cash_collateral", loan_doc.amount || 0);

                        let total_p_paid = data.total_principal_Overpay+data.total_principal_paid+data.total_principal_paid2;
                        let total_p_paid2 = data.total_interest_paid+data.total_interest_paid2;
                        let dd2 = total - (total_p_paid2+data.ppw2_balance+data.ppw4_balance);
                        let dd1 = (loan_doc.principal - (total_p_paid+data.ppw_balance)) ;
                        frm.set_value("principle_outstanding", (total_p_paid) || 0);
                        frm.set_value("pro", dd1|| 0);
                        frm.set_value("interest_outstanding", data.Interest_paid || 0);
                        frm.set_value("interest_in_arrears", data.total_interest_arreas || 0);
                        frm.set_value("interest_in_arreas", dd2 || 0);
                        frm.set_value("interest_written_off", data.ppw2_balance || 0);
                        frm.set_value("interest_outstanding", (total_p_paid2)|| 0);
                        frm.set_value("interest_waived", data.ppw4_balance || 0);
                        frm.set_value("principle_written_off", data.ppw_balance || 0);

                        let dd3 = (data.total_penalty_paid - (data.total_penalty_paid2))
                        if(parseInt(data.total_penalty_paid)<1)
                        {
                        dd3 = 0;
                        frm.set_value("penalties_paid",0);
                        frm.set_value("penalties",0);
                        frm.set_value("penalties_waived",0);
                        frm.set_value("penalties_not_yet_paid",0);
                        }else{
                        frm.set_value("penalties_paid", data.total_penalty_paid2 || 0);
                        frm.set_value("penalties", data.total_penalty_paid || 0);
                        frm.set_value("penalties_waived", data.ppw5_balance || 0);
                        frm.set_value("penalties_not_yet_paid", dd3 || 0);
                        }
                       
                        frm.set_value("paid_amount", dd3+dd2+dd1 || 0);


                        // Fetch Savings Account info
                        if (loan_doc.account_number) {
                            frappe.model.with_doc("Savings Account", loan_doc.account_number, function() {
                                let savings_doc = frappe.model.get_doc("Savings Account", loan_doc.account_number);
                                if (savings_doc) {
                                    frappe.model.with_doc("Saving Product", savings_doc.saving_product, function() {
                                        let product_doc = frappe.model.get_doc("Saving Product", savings_doc.saving_product);
                                        if (product_doc) {
                                            frm.set_value("minimum_balance", product_doc.min_required_balance);
                                            frm.set_value("savings_balance", savings_doc.balance_derived - product_doc.min_required_balance);
                                        }
                                    });
                                }
                            });
                        }
                    }
                });
            },
            error: function(xhr, status, error) {
                console.error('Error fetching loan data:', error);
                frappe.msgprint("Failed to fetch loan details.");
            },
            complete: function() {
                frappe.hide_progress();
            }
        });
    }
});