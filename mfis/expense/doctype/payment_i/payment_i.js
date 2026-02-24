frappe.ui.form.on('Payment I', {

	refresh: function(frm) {
		frm.fields_dict.get_total.$input.on('click', function() {
			// Display an alert when the button is clicked
			calculate_total_amount(frm);
		});
		
	},
    onload: function(frm) {

        var current_user = frappe.session.user;

        // Fetch the Employee document linked to the current user
        frappe.db.get_value('Employee', { 'user': current_user }, ['name','branch'], function(r) {
            if (r && r.name) {
                // Load the full Employee document
                let user_branch = r.branch;
                
				frm.set_value('branch', user_branch);
                frm.set_df_property('branch', 'read_only', 1);

                frappe.model.with_doc('Employee', r.name, function() {
                    var employee_doc = frappe.model.get_doc('Employee', r.name);
                    var current_user2 = employee_doc.name;
  
  
                    // Call server-side method to check interim transaction access
                    frappe.call({
                        method: 'mfis.clients.check_interim_transaction_accessw',
                        args: {
                            user: current_user2,
                            current_date: frappe.datetime.nowdate()
                        },
                        callback: function(r) {
                            if (r.message) {
  
                                if(frm.doc.flagged == 0){
                                    frm.add_custom_button('Flag Transaction', () => {
                                        // Show a dialog to collect the reason for flagging
                                        let d = new frappe.ui.Dialog({
                                            title: 'Flag Transaction',
                                            fields: [
                                                {
                                                    label: 'Reason for flagging',
                                                    fieldname: 'reason',
                                                    fieldtype: 'Text',
                                                    reqd: 1 // make this field required
                                                }
                                            ],
                                            primary_action_label: 'Submit',
                                            primary_action(values) {
                                                // Ask for confirmation
                                                frappe.confirm('Are you sure you want to proceed? Flagging cannot be reversed !', 
                                                    () => {
                                                        // Make server call if confirmed
                                                        frappe.call('mfis.clients.update_transactionpy', {
                                                            docer: "Payment I",
                                                            docname: frm.doc.name,
                                                            reason: values.reason // pass reason from dialog
                                                        }).then(r => {
                                                            frappe.msgprint({
                                                                title: __('Notification'),
                                                                indicator: 'green',
                                                                message: __('Transaction Flagged successfully')
                                                            });
                                                        })
                                                    }, () => {
                                                        // Cancelled
                                                    });
                                                d.hide(); // close the dialog after submission
                                            }
                                        });
                                    
                                        d.show(); // Show the dialog to user
                                    });
                                    
                                }
  
                                // Ensure the button is added only once
                             
                            }
                        }
                    });
                });
            }
        });

        // Hide all fields except 'choose_payment_type' on load
        hide_all_fields_except(frm, 'choose_payment_type');

        // Add a total_cost field to the main form if it doesn't exist
        add_total_cost_field(frm);

        // Add event listeners to update total cost when qty or unit fields change
        frm.fields_dict['expenses'].grid.get_field('qty').get_change_event = function() {
            update_total_cost(frm);
        };
        frm.fields_dict['expenses'].grid.get_field('unit').get_change_event = function() {
            update_total_cost(frm);
        };
    },

	

    choose_payment_type: function(frm) {
        // Fetch user branch accounts and set the query dynamically
        get_user_branch_accounts(function(accounts) {
            frm.fields_dict['expenses'].grid.get_field('credit').get_query = function(doc, cdt, cdn) {
                return {
                    filters: [
                        ['name', 'in', accounts]
                    ]
                };
            };

            // Set debit field queries based on payment type
            if (frm.doc.choose_payment_type === "Asset Payment") {
                frm.fields_dict['expenses'].grid.get_field('debit').get_query = function(doc, cdt, cdn) {
                    return {
                        filters: [
                            ['root_type', '=', 'Asset']
                        ]
                    };
                };
            } else if (frm.doc.choose_payment_type === "Expense Payment") {
                frm.fields_dict['expenses'].grid.get_field('debit').get_query = function(doc, cdt, cdn) {
                    return {
                        filters: [
                            ['root_type', '=', 'Expense']
                        ]
                    };
                };
            } else if (frm.doc.choose_payment_type === "Liability Payment") {
                frm.fields_dict['expenses'].grid.get_field('debit').get_query = function(doc, cdt, cdn) {
                    return {
                        filters: [
                            ['root_type', '=', 'Liability']
                        ]
                    };
                };
            } else {
                // Clear the debit field query to show all options
                frm.fields_dict['expenses'].grid.get_field('debit').get_query = function(doc, cdt, cdn) {
                    return {};
                };
            }

            // Refresh the grid to ensure query changes are applied
            frm.fields_dict['expenses'].grid.refresh();

            // Show all fields after fetching branch accounts
            show_all_fields(frm);
        }, frm);
    }
});

function hide_all_fields_except(frm, exception_fieldname) {
    frm.fields.forEach(function(field) {
        if (field.fieldname !== exception_fieldname) {
            frm.toggle_display(field.fieldname, false);
        }
    });
}

function show_all_fields(frm) {
    frm.fields.forEach(function(field) {
        frm.toggle_display(field.fieldname, true);
    });
}

function generateRandomNumber() {
    // Get current time in milliseconds
    let now = new Date().getTime();
    
    // Use the last 8 digits of the milliseconds as the random number
    let randomNumber = now % 100000000; // Get the last 8 digits
    // Ensure it's 8 digits (pad with leading zeros if necessary)
    return String(randomNumber).padStart(8, '0');
}

function get_user_branch_accounts(callback, frm) {
    let accounts = [];

    let randomNumber = generateRandomNumber();
    frm.set_value("payment_mode", randomNumber);
    // frm.set_value("employee_name", employee.branchr);
    // frm.set_value("approval_status", employee.mobile);
    
    let date = new Date(); // Current date
    frm.set_value("posting_date", date.toISOString().split('T')[0]);
    
    // Fetch the related accounts from each branch
    frappe.call({
        method: "frappe.client.get_value",
        args: {
            doctype: "Branch",
            fieldname: ["expense_account","provision_for_bad_loans", "default_bank_account"],
            filters: {
                name: frm.doc.branch
            }
        },
        callback: function(response) {
            if (response.message) {
                if (response.message.default_bank_account) {
                    accounts.push(response.message.default_bank_account);
                }
                if (response.message.expense_account) {
                    accounts.push(response.message.expense_account);
                }

                if (response.message.provision_for_bad_loans) {
                    accounts.push(response.message.provision_for_bad_loans); // Add it here
                }

                // Invoke the callback with the accounts
                callback(accounts);
            } else {
                // If no accounts are found, log an error
                frappe.msgprint(__('No accounts found for the selected branch.'));
                callback(accounts);
            }
        }
    });
    
}

function calculate_total_amount(frm) {
    var total_amount = 0;
	frm.clear_table('payment_analysis_dimension');
    frm.doc.expenses.forEach(function(row) {
        total_amount += (row.qty * row.cost);
		var new_row = frm.add_child('payment_analysis_dimension');
		new_row.desc = row.description;
        new_row.branch = frm.doc.branch;


    });

	frm.refresh_field('payment_analysis_dimension');
	frm.set_value('grand_total', total_amount);
	frappe.call({
		method: "mfis.clients.amount_to_words",
		args: {
			amount: total_amount
		},
		callback: function(response) {
			if (response.message) {
				frm.set_value('amount_in_words', response.message+" Shillings Only");
				
			} else {
				console.error("Error:", response);
			}
		}
	});

	
	
}
