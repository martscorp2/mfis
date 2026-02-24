// Copyright (c) 2022, Abbey and contributors
// For license information, please see license.txt
frappe.ui.form.on('Loan Application Plus', {
    refresh: function(frm) {

if (frappe.session.user === "Administrator" && !frm.doc.savings_id) {
    frm.add_custom_button("Add Skipped Security", function () {
        frappe.prompt(
            [
                {
                    fieldname: "amount",   // MUST be "amount"
                    fieldtype: "Currency",
                    label: "Security Amount",
                    reqd: 1
                }
            ],
            function (values) {
                console.log(values); // 👈 DEBUG

                frappe.call({
                    method: "mfis.clients.add_skipped_security",
                    args: {
                        account: frm.doc.account_number,
                        client_name: frm.doc.client_name,
                        amount: values.amount   
                    },
                    callback: function (r) {
                        if (!r.exc) {
                            frappe.msgprint("Savings Records  added successfully.");
                        }
                    }
                });
            },
            "Add Skipped Security",
            "Submit"
        );
    });
}



        frm.set_query("guarantor_name", function(doc, cdt, cdn) {
            return {
                query: "mfis.clients.get_clients_loan",
                txt: frm.doc.clients,  // Example of passing arguments; adjust as needed
                doctype: "Savings Account",
                ignore_user_permissions: 0,
                reference_doctype: "Loan Application Plus"
            };
        });

        var current_user = frappe.session.user;

        frappe.db.get_value('Employee', { 'user': current_user }, ['name','branch'], function(r) {
            if (r && r.name) {


                let user_branch = r.branch;
                frm.set_query('loan_type', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });

                frm.set_query('clients', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });

            }

        });

      
      

        
        // let is_allowed = frappe.user_roles.includes('System Manager');
        var data = frm.doc.principal;
        let loan_type = frm.doc.loan_type;
      
        var data2 = frm.doc.approved_principle

        if (frm.doc.status == 'Running' || frm.doc.status == 'Closed Loan'){
            frm.events.autopopulate_child_table3(frm);
            $('#loan-application-plus-loan_cycles_tab-tab').show();
        }else{
            $('#loan-application-plus-loan_cycles_tab-tab').hide();
        }

        if (frm.doc.status == 'Register' &&  !data2){
            
            frm.events.autopopulate_child_table4(frm);
            $('#loan-application-plus-loan_security_tab-tab').hide();
            $('#loan-application-plus-business_details_tab-tab').hide();
            $('#loan-application-plus-employment_details_tab-tab').hide();
            $('#loan-application-plus-next_of_kin_tab-tab').hide();
            $('#loan-application-plus-gaurantors_tab-tab').hide();
            // $('#loan-application-plus-working_day_settings_tab-tab').hide();
            
           
        }

        if (frm.doc.status == 'Verify Loan' ){
            
            $('.actions-btn-group').hide();

           

        
            frm.add_custom_button('Verify Loan', () => {
                let requestedAmount = frm.doc.approved_principle.toLocaleString(); // Convert to locale string for comma formatting
                let interestRate = frm.doc.loan_interest; // or set a default value if needed
                let loanTerm = frm.doc.loan_tenure; // or set a default value if needed
        
                // Prompt the user to enter the approved loan amount
                let data = prompt(
                    `Please enter the approved loan amount.\n\n` +
                    `Requested Amount: ${requestedAmount}\n` +
                    `Interest Rate: ${interestRate}%\n` +
                    `Loan Term: ${loanTerm} months\n\n` +
                    `If you do not enter an amount, the form will display an error message.`
                ,requestedAmount);
        
                // Validate the input
                if (data === null || data.trim() === '') {
                    // Handle case where no amount is entered
                    
                    frappe.msgprint('No amount entered. Please provide the approved loan amount.');
                    frm.toggle_display('approved_loan_amount2', true);
                } else {
                    // Proceed with further logic using the approved amount
                    frm.doc.approved_principle = parseFloat(data.replace(/,/g, '')); // Remove commas for internal use
                    frm.toggle_display('approved_loan_amount2', false);
                }
                if (!data) {
                    frappe.msgprint('No amount entered. Please insert approved amount.');
                    frm.toggle_display("approved_loan_amount2", true);
                } else {
                  

                    frappe.call({
                        method: "mfis.clients.get_security_deposit_amount",
                        args: {
                            loan: frm.doc.name,
                            loan_amount: data.replace(/,/g, '')
                        },
                        callback: function(response) {
                            if (response.message && response.message.status === "success") {
                                $('.actions-btn-group').show();
                                $('.primary-action').show();
                                frappe.msgprint(response.message.message);
                            } else {
                                frappe.msgprint(response.message ? response.message.message : "Unknown error");
                            }
                        },
                        error: function(xhr) {
                            console.error(xhr.responseText);
                            frappe.msgprint(`Error: ${xhr.status} ${xhr.statusText}`);
                        }
                    });
                    
                                       
         
                }
            });
        }
        
        else if (frm.doc.status == 'Apply For Loan' && frm.doc.loan_type) {
            $('.primary-action').hide();
            $('.actions-btn-group').hide();

            if (frm.doc.loan_type &&(frm.doc.loan_type.startsWith("Unsecured") || frm.doc.loan_type.toLowerCase().includes("salary"))) {
                frm.events.autopopulate_child_table(frm);
                frm.events.autopopulate_child_table2(frm);
            }
                                 
            var loan_interest = "0";
            $('#loan-application-plus-loan_security_tab-tab').show();
            $('#loan-application-plus-business_details_tab-tab').show();
            $('#loan-application-plus-employment_details_tab-tab').show();
            $('#loan-application-plus-next_of_kin_tab-tab').show();
            $('#loan-application-plus-working_day_settings_tab-tab').show();
            $('#loan-application-plus-gaurantors_tab-tab').show();
           


            frm.add_custom_button('Apply For Loan', () => {
                let loan_type = frm.doc.loan_type;

                var savings_account_doc = frappe.model.get_doc("Loan Product", frm.doc.loan_type);
               
                            // Fetch the Loan Product document and get the auto_disburse field value
                frappe.model.with_doc("Loan Product", frm.doc.loan_type, function() {
                    var savings_account_doc = frappe.model.get_doc("Loan Product", frm.doc.loan_type);
                    loan_interest = savings_account_doc.auto_disburse;

                    if (loan_interest == '1') {
             
                        let employer_name = frm.doc.employer_name;
                        let sector_of_employment = frm.doc.sector_of_employment;
                        let net_monthly_salary = frm.doc.net_monthly_salary;
                        let address_of_employer = frm.doc.address_of_employer;
                        let current_job_title = frm.doc.current_job_title;
                        let salarydate = frm.doc.salarydate;
                       
                    if (!loan_type) {
                        frappe.msgprint('Loan type is required!');
                        frm.scroll_to_field('loan_type');
                    } else if (!employer_name) {
                        frappe.msgprint('Employee name is required!');
                        frm.scroll_to_field('employer_name');
                    } else if (!sector_of_employment) {
                        frappe.msgprint('Sector of employment is required!');
                        frm.scroll_to_field('sector_of_employment');
                    } else if (!address_of_employer) {
                        frappe.msgprint('Address of employer is required!');
                        frm.scroll_to_field('address_of_employer');
                    } else if (!current_job_title) {
                        frappe.msgprint('Current job title is required!');
                        frm.scroll_to_field('current_job_title');
                    }
                    else if (!salarydate) {
                        frappe.msgprint('Salary Payment date is required!');
                        frm.scroll_to_field('net_monthly_salary');
                    }

                    else if (!net_monthly_salary) {
                        frappe.msgprint('Net monthly salary is required!');
                        frm.scroll_to_field('net_monthly_salary');
                    }   else {
                        $('.actions-btn-group').show();
                        $('.primary-action').show();
                    }
                } else{
    
                let loan_type = frm.doc.loan_type;
                let business_type = frm.doc.business_type;
                let sector = frm.doc.sector;
                let district = frm.doc.district;
                let business_area_name = frm.doc.business_area_name;
                let street_name = frm.doc.street_name;
    
                if (!loan_type) {
                    frappe.msgprint('Loan type is required!');
                    frm.scroll_to_field('loan_type');
                } else if (!business_type) {
                    frappe.msgprint('Business type is required!');
                    frm.scroll_to_field('business_type');
                } else if (!sector) {
                    frappe.msgprint('Sector is required!');
                    frm.scroll_to_field('sector');
                } else if (!district) {
                    frappe.msgprint('District is required!');
                    frm.scroll_to_field('district');
                } else if (!business_area_name) {
                    frappe.msgprint('Business area name is required!');
                    frm.scroll_to_field('business_area_name');
                } else if (!street_name) {
                    frappe.msgprint('Street name is required!');
                    frm.scroll_to_field('street_name');
                } else {
                    // If all required fields are filled, show the actions button group
                    $('.actions-btn-group').show();
                    $('.primary-action').show();
                }
                
            }
                    
                
                });

            
                
               

            });
        }else if (frm.doc.status == 'Branch Manager Approval') {

    // Check if expected_maturity_date is not 1 before sending SMS
    frappe.db.get_value('Loan Application', frm.doc.name, 'expected_maturity_date')
        .then(r => {
            let current_value = r.message.expected_maturity_date;

            if (current_value != 1) {

                $.ajax({
                    url: `${window.location.origin}/api/method/mfis.clients.smsGuarantors_app_loan?keyword=${frm.doc.name}`,
                    type: 'GET',
                    dataType: 'json',
                    success: function(response) {
                        var data2 = response.message;

                        if (data2 && data2.status === "success" && Array.isArray(data2.guarantors) && data2.guarantors.length > 0) {
                            // Collect mobile numbers
                            var mobiles = data2.guarantors.map(guarantor => guarantor.mobile).join(',');

                            // Send the SMS
                            sendOTP(mobiles, "");
                            frappe.msgprint('Guarantors have been alerted');

                            // After sending, update expected_maturity_date to 1
                            frappe.db.set_value('Loan Application', frm.doc.name, 'expected_maturity_date', 1);
                        } else {
                            frappe.msgprint(__('No guarantors found or unable to retrieve data.'));
                            console.error('Empty response data or no guarantors found.');
                        }
                    },
                    error: function(xhr, status, error) {
                        console.error('Error fetching data:', error);
                    }
                });

            } else {
                frappe.msgprint('SMS already sent — skipping.');
            }
        });
}

        

   frm.cscript.clients = function(doc, cdt, cdn) {
    var clients_account = frm.doc.clients;
    frappe.db.get_value('Savings Account', { name: clients_account }, ['client', 'client_type', 'name'], function(result) {
        if (result) {
            var client_type = result.client_type;
            var client_name = result.client;

                  if (client_type == "Joint Accounts" || client_type == "Group Account") {

           frappe.msgprint("Loans not supported for "+client_type);

                  }else{

            frm.set_value('account_number', result.name);
            frappe.db.get_value(client_type, { name: client_name }, ['title', 'first_name', 'middle_name', 'last_name', 'gender', 'date_of_birth', 'full_name', 'staff_id', 'mobile'], function(result2) {
                if (result2) {
                    frm.set_value('gender', result2.gender);
                    frm.set_value('first_name', result2.first_name);
                    frm.set_value('last_name', result2.last_name);
                    frm.set_value('middle_name', result2.middle_name);
                    frm.set_value('title', result2.title);
                    frm.set_value('date_of_birth', result2.date_of_birth);

                    const dob = new Date(result2.date_of_birth);
                    const today = new Date();

                    let age = today.getFullYear() - dob.getFullYear();
                    const m = today.getMonth() - dob.getMonth();
                    if (m < 0 || (m === 0 && today.getDate() < dob.getDate())) {
                        age--;
                    }

                    frm.set_value('age_of_applicant', age);
                   


                    frm.set_value('savings_portfolio', result2.staff_id);
                    frm.set_value('client_name', result2.full_name);
                    frm.set_value('mobile_contacts', result2.mobile);
                } else {
                    frappe.msgprint("No document found with the specified client name.");
                }
            });


                  }


        } else {
            frappe.msgprint("No Savings Account document found with the specified name.");
        }
    });
};

        
        console.log(frappe.session)
        var user_email = frappe.session.user;
        
// Get the value of the 'name' field from the 'Employee' doctype where the 'user' field matches user_email
frappe.db.get_value('Employee', { user: user_email }, 'name', function(result) {
    // Check if the result contains a 'name' field
    if (result && result.name) {
        // Store the retrieved name in the selectedAccount variable
        var selectedAccount = result.name;

        // Set the value of the 'loan_portfolio' field in the form to the retrieved name
        // frm.set_value('loan_portfolio', selectedAccount);

        // Alert the retrieved name
      
    } else {
        // Log an error message if no matching Employee document is found
    //    frappe.msgprint("No Employee document found with the specified email.");
    }
});

frm.cscript.approved_principle = function(doc, cdt, cdn) {
    var clients_account = frm.doc.loan_type;
    frappe.db.get_value('Loan Product', { name: clients_account }, ['default_principal','grace_on_principal_payment','default_interest_rate', 'default_loan_term', 'repayment_frequency_type', 'interest_per'], function(result2) {
        if (result2) {
 
            var dailyInterestRate = (frm.doc.loan_interest / 100) / 30;
            var interestAmount = dailyInterestRate * frm.doc.approved_principle * frm.doc.loan_tenure;
            
            frm.set_value('loan_interest_expected', interestAmount);
            
            
                                  

        } else {
            frappe.msgprint("No Loan Product found with the specified name.");
        }
    });
};



frm.cscript.loan_type = function(doc, cdt, cdn) {
    var clients_account = frm.doc.loan_type;
    frappe.db.get_value('Loan Product', { name: clients_account}, ['default_principal','is_cash_loan','grace_on_principal_payment','default_collection_fees','default_interest_rate', 'default_loan_term', 'repayment_frequency_type', 'interest_per'], function(result2) {
        if (result2) {
 
                  var intam = (result2.default_interest_rate / 100)/30 * result2.default_principal * result2.default_loan_term;
                  var prp = 0.0;
                  prp = (result2.default_principal + intam) / result2.default_loan_term;
                  prp = prp.toFixed(2);  // prp is now a string with 2 decimal places
                  
                  frm.set_value('loan_interest_expected', intam);
                    frm.set_value('loan_interest', result2.default_interest_rate);
                  
                    frm.set_value('collection_fees', result2.default_collection_fees);
                    frm.set_value('installments', prp +" Shs Installment Per "+ result2.repayment_frequency_type.replace("s",""));
                    frm.set_value('loan_tenure', result2.default_loan_term);
                    frm.set_value('is_cash_loan', result2.is_cash_loan);
                    // frm.set_value('loan_tenure', result2.default_loan_term+ " "+result2.repayment_frequency_type+"(s)");
                    frm.set_value('grace_period_on_disbursment', result2.grace_on_principal_payment);
                    frm.set_value('approved_principle', result2.default_principal);
                    frm.set_value('payment_intervals', result2.repayment_frequency_type);
                    frm.set_value('payment_intervals', result2.repayment_frequency_type);
                    

        } else {
            frappe.msgprint("No Loan Product found with the specified name.");
        }
    });
};



async function sendOTP(numbersString, namaa) {
    try {

       
        const message = ` You have served as guarantor for  ${frm.doc.client_name} - UGX ${frm.doc.principal.toLocaleString()}.`;

        const url = `https://mortarbulksms.online/apisend_uwezo2.php?number=${encodeURIComponent(numbersString.replace("-", ""))}&name=${encodeURIComponent(message)}`;
        const headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': 'Bearer 68o3IgTdNwAvm0BBGDVeklrdUoJKXDIzRWRpYzRVIP5MKr4CPkpfZJAjc38He1lDtDTGXIJy6BwLkO8x'
        };

        const response = await fetch(url, {
            method: 'GET',
            headers: headers
        });

        if (!response.ok) {
            throw new Error('Failed to send OTP. Server returned status: ' + response.status);
        }

        const responseData = await response.json();

        return {
            otp: responseData.otp,
            message: responseData.message
        };
    } catch (error) {
        console.error('Error:', error.message);
        throw new Error('Failed to send OTP');
    }
}


        if (frm.doc.status == 'Running' ){

            var current_user = frappe.session.user;
            frappe.db.get_value('Employee', { 'user': current_user }, 'roles', function(r) {
                if (r && r.roles) {
                    let roles = r.roles;
               
                   if(roles=="Assistant Accountant"){
                    frm.add_custom_button('Disburse Loan', () => {
                        frappe.new_doc("Loan Disbursement",
                                {
                                    "Loan Application Plus": frm.doc.name,
                                    "amount": frm.doc.principal,
                                    "loan": frm.doc.name,
                                    // "date": frm.doc.expected_disbursement_date
                                }
                            )
                    })
                   }
                 
    
                } });
                
        

            frm.add_custom_button('Change Officer', () => {
                let d = new frappe.ui.Dialog({
                    title: 'Change Officer',
                    fields: [
                        {
                            label: 'Change Loan Officer',
                            fieldname: 'staff_id',
                            fieldtype: 'Link',
                            default: frm.doc.loan_portfolio,
                            options: 'Employee',
                            get_query: () => {
                                return {
                                    filters: {
                                       
                                        'roles': 'Credit Officer',
                                        'branch': frm.doc.branch
                                    }
                                };
                            }
                        },
                        {
                            label: 'Change Credit Officer ',
                            fieldname: 'account',
                            fieldtype: 'Link',
                            default: frm.doc.name,
                            options: 'Client',
                            hidden: 1
                        }
                    ],
                    primary_action_label: 'Submit',
                    primary_action(values) {
                        frappe.call({
                            method: 'mfis.client.doctype.client.client.change_officer3',
                            args: values,
                            btn: $('.primary-action'),
                            freeze: true,
                            callback: (r) => {
                                console.log('success');
                                frappe.show_alert({
                                    message: __("Savings officer changed"),
                                    indicator: 'green'
                                }, 5);
                            },
                            error: (r) => {
                                frappe.throw('Something went wrong, try again');
                            }
                        });
    
                        d.hide();
                    }
                });
                d.show();
            }, 'Change Loan Officer');
        }

        if (1){

            frm.add_custom_button('Make Repayment', () => {
                frappe.new_doc("Loan Repayment", {
                    "Loan Application Plus": frm.doc.name,
                    "created_on": frappe.datetime.now_date(),
                    "branch": frm.doc.branch
                })
            })


          

            frm.fields_dict.official_demand_letter_1.$input.on('click', function() {
                // Extracting variables from frm.doc
                 // Extracting variables from frm.doc
                 var name = frm.doc.client_name;
                 var refNo = frm.doc.name; // Replace with dynamic reference number
                 var loanApprovalDate = frm.doc.creation; // Assuming getCurrentDate() retrieves current date
                 var principalAmount = frm.doc.principal;
                 var loanPurpose = frm.doc.loan_purpose;
                 var interestRate = frm.doc.loan_interest + frm.doc.collection_fees;
                 var collection_fees = frm.doc.collection_fees;
                 var loanPeriod = frm.doc.loan_tenure;
                 var emergencyFee = "1%";
                 var penaltyRate = frm.doc.installments;
                 var earlySettlementCharge = interestRate+collection_fees;
                 var cashCollateral = "25% of the principal loan sum";
                 var guarantors = "NABUUMA SAFINA, MUTUMBA FAHAD, and NSAMBA BRIAN";
                 var phoneNumber = frm.doc.mobile_contacts  // Default phone number
             
              window.open(`${window.location.origin}/app/first-demand-letter?name=${name}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`, '_blank');

                // Open the link in a new tab/window
            });

            frm.fields_dict.official_demand_letter_2.$input.on('click', function() {
                // Extracting variables from frm.doc
                var name = frm.doc.client_name;
                var refNo = frm.doc.name; // Replace with dynamic reference number
                var loanApprovalDate = frm.doc.creation; // Assuming getCurrentDate() retrieves current date
                var principalAmount = frm.doc.principal;
                var loanPurpose = frm.doc.loan_purpose;
                var interestRate = frm.doc.loan_interest + frm.doc.collection_fees;
                var collection_fees = frm.doc.collection_fees;
                var loanPeriod = frm.doc.loan_tenure;
                var emergencyFee = "1%";
                var penaltyRate = frm.doc.installments;
                var earlySettlementCharge = interestRate+collection_fees;
                var cashCollateral = "25% of the principal loan sum";
                var guarantors = "NABUUMA SAFINA, MUTUMBA FAHAD, and NSAMBA BRIAN";
                var phoneNumber = frm.doc.mobile_contacts  // Default phone number
            
             window.open(`${window.location.origin}/app/second-demand-letter?name=${name}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`, '_blank');

                // Open the link in a new tab/window
            });


            frm.fields_dict.offer_letter.$input.on('click', function() {
                // Extracting variables from frm.doc
               // Extracting variables from frm.doc
               var name = frm.doc.client_name;
               var refNo = frm.doc.name; // Replace with dynamic reference number
               var loanApprovalDate = frm.doc.creation; // Assuming getCurrentDate() retrieves current date
               var principalAmount = frm.doc.approved_principle;
               var loanPurpose = frm.doc.loan_purpose;
               var interestRate = frm.doc.loan_interest + frm.doc.collection_fees;
               var collection_fees = frm.doc.collection_fees;
               var loanPeriod = frm.doc.loan_tenure;
               var emergencyFee = "1%";
               var penaltyRate = frm.doc.installments;
               var earlySettlementCharge = interestRate+collection_fees;
               var cashCollateral = frm.doc.amount;
               var guarantors = "NABUUMA SAFINA, MUTUMBA FAHAD, and NSAMBA BRIAN";
               var phoneNumber = frm.doc.mobile_contacts  // Default phone number
               var nin = "";
               var bussinessaddresss = "";
               var guaratorssesss = "";


               let savings_account = frm.doc.clients;  

               if (savings_account) {
                   frappe.db.get_doc("Savings Account", savings_account).then(sa => {
                       // get client type and client id
                       let cltype = sa.client_type;
                       let client = sa.client;
           
                       if (cltype && client) {
                           frappe.db.get_doc(cltype, client).then(c2 => {
                               // get the last identifier
                               let lastIdentifier = c2.identifiers.at(-1); // or slice(-1)[0]
           
                               if (lastIdentifier) {
                                    nin = lastIdentifier.id_number;
                                   console.log("NIN:", nin);
                                
                               }
                           });
                       }
                   });
               }
               
               if (frm.doc.guarantors && frm.doc.guarantors.length > 0) {
               frm.doc.guarantors.forEach(row => {
                   frappe.db.get_doc(row.cltype, row.client).then(clientDoc => {
                      
                      clientDoc.identifiers.forEach(row2 => {
                      
                          guaratorssesss += clientDoc.full_name +" (Mobile : "+ clientDoc.mobile +", Id Number : "+row2.id_number +")--";

                          
               
             
                   frappe.db.get_doc(row.cltype, row.client).then(c2 => {
                       c2.identifiers.forEach(row => {
                      
                       
                           bussinessaddresss =  frm.doc.district+","+frm.doc.business_area_name+"-"+frm.doc.street_name+","+frm.doc.arcade_name+","+frm.doc.shop_no;
                           if(frm.doc.payment_intervals === "Days"){
                            window.open(`${window.location.origin}/app/offer-letter-1?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&businessAddress=${bussinessaddresss}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`, '_blank');

                        }else{
                            
                            var bussinessaddresss2 = frm.doc.address_of_employer;
                            window.open(`${window.location.origin}/app/offer-letter-12?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&businessAddress=${bussinessaddresss2}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod*30}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`, '_blank');

                        }
                       });
                       
                   });
            
                     
                   });
                   
                   });
               });
            }else{
                guaratorssesss ="N/A";

                          
               
                frappe.db.get_doc('Savings Account', frm.doc.clients).then(c1 => {
                   
                    frappe.db.get_doc(c1.client_type, c1.client).then(c2 => {
                        c2.identifiers.forEach(row => {
                       
                            bussinessaddresss =  frm.doc.district+","+frm.doc.business_area_name+"-"+frm.doc.street_name+","+frm.doc.arcade_name+","+frm.doc.shop_no;
 
                            if(frm.doc.payment_intervals === "Days"){
                                window.open(`${window.location.origin}/app/offer-letter-1?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&businessAddress=${bussinessaddresss}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`, '_blank');

                            }else{
                                
                                var bussinessaddresss2 = frm.doc.address_of_employer;
                                window.open(`${window.location.origin}/app/offer-letter-12?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&businessAddress=${bussinessaddresss2}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`, '_blank');

                            }

                        });
                        
                    });
                });
            }
               
                // Open the link in a new tab/window
            });
           

            frm.fields_dict.loan_agreement.$input.on('click', function() {
                // Extracting variables from frm.doc
                var name = frm.doc.client_name;
                var refNo = frm.doc.name; // Replace with dynamic reference number
                var loanApprovalDate = frm.doc.creation; // Assuming getCurrentDate() retrieves current date
                var principalAmount = frm.doc.approved_principle;
                var loanPurpose = frm.doc.loan_purpose;
                var interestRate = frm.doc.loan_interest + frm.doc.collection_fees;
                var collection_fees = frm.doc.collection_fees;
                var loanPeriod = frm.doc.loan_tenure;
                var emergencyFee = "1%";
                var penaltyRate = frm.doc.installments;
                var earlySettlementCharge = interestRate+collection_fees;
                var cashCollateral = frm.doc.amount;
                var guarantors = "NABUUMA SAFINA, MUTUMBA FAHAD, and NSAMBA BRIAN";
                var phoneNumber = frm.doc.mobile_contacts  // Default phone number
                var nin = "";
                var bussinessaddresss = "";
                var guaratorssesss = "";
                var grace_period_on_disbursment = frm.doc.grace_period_on_disbursment;
                var land_column = frm.doc.land_column;
              
                var purchaseddate = frm.doc.purchaseddate;
                var purchase_price = frm.doc.purchase_price;
                var boudaries_of_the_land = frm.doc.boudaries_of_the_land;
                var location_of_land3 = frm.doc.location_of_land3;

                var purchaseddate = frm.doc.purchaseddate;

                // Check if empty, null, or undefined
                if (!purchaseddate || purchaseddate.trim() === "") {
                    purchaseddate = "naraaaa";
                }
                

                let savings_account = frm.doc.clients;  

                if (savings_account) {
                    frappe.db.get_doc("Savings Account", savings_account).then(sa => {
                        // get client type and client id
                        let cltype = sa.client_type;
                        let client = sa.client;
            
                        if (cltype && client) {
                            frappe.db.get_doc(cltype, client).then(c2 => {
                                // get the last identifier
                                let lastIdentifier = c2.identifiers.at(-1); // or slice(-1)[0]
            
                                if (lastIdentifier) {
                                     nin = lastIdentifier.id_number;
                                    console.log("NIN:", nin);
                                 
                                }
                            });
                        }
                    });
                }

                if (frm.doc.guarantors && frm.doc.guarantors.length > 0) {
                frm.doc.guarantors.forEach(row => {
                    frappe.db.get_doc(row.cltype, row.client).then(clientDoc => {
                       
                       clientDoc.identifiers.forEach(row2 => {
                       
                           guaratorssesss += clientDoc.full_name +" (Mobile : "+ clientDoc.mobile +", Id Number : "+row2.id_number +")--";

                           
                
              
        
                    frappe.db.get_doc(row.cltype, row.client).then(c2 => {
                        c2.identifiers.forEach(row => {
                          
                     
                       

                            bussinessaddresss = frm.doc.district+","+frm.doc.business_area_name+"-"+frm.doc.street_name+","+frm.doc.arcade_name+","+frm.doc.shop_no;
                            if (frm.doc.payment_intervals == "Days") {
                                if (frm.doc.loan_type && frm.doc.loan_type.toLowerCase().includes("cash secured") ) {
                                    window.open(`${window.location.origin}/app/loan-agreement4?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                }else if (frm.doc.loan_type && frm.doc.loan_type.toLowerCase().includes("secured") && !frm.doc.loan_type.toLowerCase().includes("unsecured")) {
                                    window.open(`${window.location.origin}/app/loan-agreement3?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                }  else {
                                    window.open(`${window.location.origin}/app/loan-agreement?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                }
                            } else {
                                var bussinessaddresss2 = frm.doc.address_of_employer;
                                if (frm.doc.loan_type && frm.doc.loan_type.toLowerCase().includes("cash secured") ) {
                                    window.open(`${window.location.origin}/app/loan-agreement4?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                }else if (frm.doc.loan_type && frm.doc.loan_type.toLowerCase().includes("secured") && !frm.doc.loan_type.toLowerCase().includes("unsecured")) {
                                    window.open(`${window.location.origin}/app/loan-agreement3?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss2}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                } else {
                                    window.open(`${window.location.origin}/app/loan-agreement2?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss2}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                }
                            }
                            
                            

                        });
                        
                    });

             
                      
                    });
                    
                    });
                });

            }else{
                guaratorssesss = "N/A";

                          
                
                frappe.db.get_doc('Savings Account', frm.doc.clients).then(c1 => {
                  
                    frappe.db.get_doc(c1.client_type, c1.client).then(c2 => {
                        c2.identifiers.forEach(row => {
                      
                            bussinessaddresss = frm.doc.district+","+frm.doc.business_area_name+"-"+frm.doc.street_name+","+frm.doc.arcade_name+","+frm.doc.shop_no;
                            if (frm.doc.payment_intervals == "Days") {
                                if (frm.doc.loan_type && frm.doc.loan_type.toLowerCase().includes("cash secured") ) {
                                    window.open(`${window.location.origin}/app/loan-agreement4?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                }else if (frm.doc.loan_type && frm.doc.loan_type.toLowerCase().includes("secured") && !frm.doc.loan_type.toLowerCase().includes("unsecured")) {
                                    window.open(`${window.location.origin}/app/loan-agreement3?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                } else {
                                    window.open(`${window.location.origin}/app/loan-agreement?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                }
                            } else {
                                var bussinessaddresss2 = frm.doc.address_of_employer;
                                if (frm.doc.loan_type && frm.doc.loan_type.toLowerCase().includes("cash secured") ) {
                                    window.open(`${window.location.origin}/app/loan-agreement4?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss2}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                }else if (frm.doc.loan_type && frm.doc.loan_type.toLowerCase().includes("secured") && !frm.doc.loan_type.toLowerCase().includes("unsecured")) {
                                    window.open(`${window.location.origin}/app/loan-agreement3?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss2}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                } else {
                                    window.open(`${window.location.origin}/app/loan-agreement2?name=${name}&guaratorssesss=${guaratorssesss}&nin=${nin}&gr=${grace_period_on_disbursment}&businessAddress=${bussinessaddresss2}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}&purchaseddate=${purchaseddate}&purchase_price=${purchase_price}&boudaries_of_the_land=${boudaries_of_the_land}&location_of_land3=${location_of_land3}`, '_blank');
                                }
                            }
                            
                            

                        });
                        
                    });
                });
            }
                
              

                // Open the link in a new tab/window
            });
            frm.fields_dict.loan_schedule.$input.on('click', function() {
                // Extracting variables from frm.doc
                var name = frm.doc.client_name;
                var is_cash_loan = frm.doc.is_cash_loan;
                var refNo = frm.doc.name; // Replace with dynamic reference number
                var loanApprovalDate = frm.doc.creation; // Assuming getCurrentDate() retrieves current date
                var principalAmount = frm.doc.approved_principle;
                var loanPurpose = frm.doc.loan_purpose;
                var interestRate = frm.doc.loan_interest + frm.doc.collection_fees;
                var collection_fees = frm.doc.collection_fees;
                var loanPeriod = frm.doc.loan_tenure;
                var loantype= frm.doc.loan_type;
                var salarydate= frm.doc.salarydate;
                var emergencyFee = "1%";
                var penaltyRate = frm.doc.installments;
                var earlySettlementCharge = interestRate+collection_fees;
                var grace_period_on_disbursment = frm.doc.grace_period_on_disbursment;
                var cashCollateral = "25% of the principal loan sum";
                var guarantors = "NABUUMA SAFINA, MUTUMBA FAHAD, and NSAMBA BRIAN";
                var phoneNumber = frm.doc.mobile_contacts ; // Default phone number
                 var payment_intervals  = frm.doc.payment_intervals ;
                 if(is_cash_loan == "1"){
                    window.open(`${window.location.origin}/app/loan-simulator?name=${name}&payment_intervals=${payment_intervals}&grace_period_on_disbursment=${grace_period_on_disbursment}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loantype=${loantype}&salarydate=${salarydate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`, '_blank');

                 }else{
                    window.open(`${window.location.origin}/app/loan-simulator?name=${name}&payment_intervals=${payment_intervals}&grace_period_on_disbursment=${grace_period_on_disbursment}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loantype=${loantype}&salarydate=${salarydate}&loanPeriod=${loanPeriod}&emergencyFee=${emergencyFee}&penaltyRate=${penaltyRate}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`, '_blank');

                 }

                // Open the link in a new tab/window
            });

            frm.add_custom_button('Change Loan Office', () => {
                let d = new frappe.ui.Dialog({
                    title: 'Change Loan Officer',
                    fields: [
                        {
                            label: 'Loan Officer',
                            fieldname: 'credit_officer',
                            fieldtype: 'Link',
                            default: frm.doc.credit_officer,
                            options: 'Employee'
                        },
                        {
                            label: 'Loan',
                            fieldname: 'loan',
                            fieldtype: 'Link',
                            default: frm.doc.name,
                            options: 'Loan',
                            hidden: 1
                        },

                    ],
                    primary_action_label: 'Submit',
                    primary_action(values) {
                        frappe.call({
                            method: 'mfis.mfis.doctype.loan_application_plus.loan_application_plus.change_officer',
                            args: values,
                            btn: $('.primary-action'),
                            freeze: true,
                            callback: (r) => {
                                console.log('success')
                                frappe.show_frappe.msgprint({
                                    message: __("Loan officer changed"),
                                    indicator: 'green'
                                }, 5)
                            },
                            error: (r) => {
                                frappe.throw('Something went wrong, try again')
                            }
                        })

                        d.hide();
                    }
                })

                d.show()
            }, 'Manage')

            frm.add_custom_button('Waive Loan II', () => {
                frappe.new_doc("Waive Loan II",
                        {
                            "loan": frm.doc.name,
                        }
                    )
            }, 'Manage')

            frm.add_custom_button('Write Off Loan II', () => {
                frappe.new_doc("Write Off Loan II",
                        {
                            "loan": frm.doc.name,
                        }
                    )
            }, 'Manage')

            frm.add_custom_button('Add Penalty', () => {
                frappe.new_doc("Loan Penalty II",
                        {
                            "Loan Application Plus": frm.doc.name,
                        }
                    )
            }, 'Manage')

            frm.add_custom_button('Close Loan', () => {
                frappe.new_doc("Loan Closure II",
                        {
                            "Loan Application Plus": frm.doc.name,
                        }
                    )
            }, 'Manage')


            frm.add_custom_button("Undo Disbursement", () => {
                // Step 1: Prompt for reason
                frappe.prompt([
                    {
                        label: 'Reason for Reversal',
                        fieldname: 'reason',
                        fieldtype: 'Small Text',
                        reqd: 1
                    }
                ], (values) => {
                    // Step 2: Ask for confirmation after reason is entered
                    frappe.confirm(
                        'Are you sure you want to Reverse All Loan Transactions? This cannot be reversed!',
                        () => {
                            // Step 3: Make server call if confirmed
                            frappe.call({
                                method: 'mfis.clients.update_transactionl',
                                args: {
                                    docer: "Loan Application Plus",
                                    docname: frm.doc.name,
                                    reason: values.reason,
                                    account: ""
                                },
                                callback: function(r) {
                                    if (!r.exc) {
                                        frappe.msgprint({
                                            title: __('Notification'),
                                            indicator: 'green',
                                            message: __('Loan Reversed successfully')
                                        });
                                        frm.reload_doc();
                                    }
                                }
                            });
                        },
                        () => {
                            // Cancelled by user
                        }
                    );
                });
            }, 'Manage');
            
            const docName = frm.doc.name || "";

            // Check if the doc.name starts with "Loan/"
            if (docName.startsWith("LOAN/")) {
                var payment_intervals = frm.doc.payment_intervals;
            if(payment_intervals=="Days"){
                frm.add_custom_button(__('Select Statement'), () => {
                    let d = new frappe.ui.Dialog({
                        title: __('Select Statement'),
                        fields: [
                            {
                                label: __('Statement Type'),
                                fieldname: 'statement_type',
                                fieldtype: 'Select',
                                options: [
                               
                                 
                                    { 'value': '2', 'label': __('Loan Statement ') }
                                ],
                                default: '2',
                            },
                        ],
                        primary_action_label: __('Generate'),
                        primary_action(values) {
                            const statementType = values.statement_type;
                                var name = frm.doc.client_name;
                    var refNo = frm.doc.name; // Replace with dynamic reference number
                    var loanApprovalDate = frm.doc.creation; // Assuming getCurrentDate() retrieves current date

                    
                    var principalAmount = frm.doc.principal;
                    var loanPurpose = frm.doc.loan_purpose;
                    var interestRate = frm.doc.loan_interest;
                    var collection_fees = frm.doc.collection_fees;
                    var loanPeriod = frm.doc.loan_tenure;
                    var earlySettlementCharge  = "1%";
                    var payment_intervals = frm.doc.payment_intervals;
                    var grace_period_on_disbursment = frm.doc.grace_period_on_disbursment;
                    var cashCollateral = "25% of the principal loan sum";
                    var guarantors = "NABUUMA SAFINA, MUTUMBA FAHAD, and NSAMBA BRIAN";
                    var phoneNumber = frm.doc.mobile_contacts  // Default phone number
                
                            const branch = frm.doc.branch; // Assuming the branch information is available in frm.doc
                
                            let reportUrl = '';
                            if (statementType === '1') {
                                // Loan Statement report URL
                                reportUrl = `${window.location.origin}/app/loan-statement3?name=${name}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&payment_intervals=${payment_intervals}&grace_period_on_disbursment=${grace_period_on_disbursment}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`;
                                window.open(reportUrl, '_blank');
                                d.hide();
                            } else if (statementType === '2') {
                                // Loan Statement 2 URL
                                reportUrl = `${window.location.origin}/app/query-report/Loan%20Statement-MG?branch=${branch}&loan=${refNo}`;
                                window.open(reportUrl, '_blank');
                                d.hide();
                            }else{
                                alert("Choose Loan Statement Type");
                            }
                
                            // Open the report in a new tab
                          
                        }
                    });
                
                    d.show();
                }, __('Load Statement'));
            }else if(payment_intervals=="Months"){
                frm.add_custom_button(__('Select Statement'), () => {
                    let d = new frappe.ui.Dialog({
                        title: __('Select Statement'),
                        fields: [
                            {
                                label: __('Statement Type'),
                                fieldname: 'statement_type',
                                fieldtype: 'Select',
                                options: [
                               
                                 
                                    { 'value': '2', 'label': __('Loan Statement ') }
                                ],
                                default: '2',
                            },
                        ],
                        primary_action_label: __('Generate'),
                        primary_action(values) {
                            const statementType = values.statement_type;
                                var name = frm.doc.client_name;
                    var refNo = frm.doc.name; // Replace with dynamic reference number
                    var loanApprovalDate = frm.doc.creation; // Assuming getCurrentDate() retrieves current date
                    var principalAmount = frm.doc.principal;
                    var loanPurpose = frm.doc.loan_purpose;
                    var interestRate = frm.doc.loan_interest;
                    var collection_fees = frm.doc.collection_fees;
                    var loanPeriod = frm.doc.loan_tenure;
                    var earlySettlementCharge  = "1%";
                    var payment_intervals = frm.doc.payment_intervals;
                    var grace_period_on_disbursment = frm.doc.grace_period_on_disbursment;
                    var cashCollateral = "25% of the principal loan sum";
                    var guarantors = "NABUUMA SAFINA, MUTUMBA FAHAD, and NSAMBA BRIAN";
                    var phoneNumber = frm.doc.mobile_contacts  // Default phone number
                
                            const branch = frm.doc.branch; // Assuming the branch information is available in frm.doc
                
                            let reportUrl = '';
                            if (statementType === '1') {
                                // Loan Statement report URL
                                reportUrl = `${window.location.origin}/app/loan-statement3?name=${name}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&payment_intervals=${payment_intervals}&grace_period_on_disbursment=${grace_period_on_disbursment}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`;
                                window.open(reportUrl, '_blank');
                                d.hide();
                            } else if (statementType === '2') {
                                // Loan Statement 2 URL
                                reportUrl = `${window.location.origin}/app/query-report/Loan%20Statement-W?branch=${branch}&loan=${refNo}`;
                                window.open(reportUrl, '_blank');
                                d.hide();
                            }else{
                                alert("Choose Loan Statement Type");
                            }
                
                            // Open the report in a new tab
                          
                        }
                    });
                
                    d.show();
                }, __('Load Statement'));
            }

            
            
        }else{

            var payment_intervals = frm.doc.payment_intervals;
            if(payment_intervals=="Days"){
                frm.add_custom_button(__('Select Statement'), () => {
                    let d = new frappe.ui.Dialog({
                        title: __('Select Statement'),
                        fields: [
                            {
                                label: __('Statement Type'),
                                fieldname: 'statement_type',
                                fieldtype: 'Select',
                                options: [
                               
                                 
                                    { 'value': '2', 'label': __('Loan Statement ') }
                                ],
                                default: '2',
                            },
                        ],
                        primary_action_label: __('Generate'),
                        primary_action(values) {
                            const statementType = values.statement_type;
                                var name = frm.doc.client_name;
                    var refNo = frm.doc.name; // Replace with dynamic reference number
                    var loanApprovalDate = frm.doc.creation; // Assuming getCurrentDate() retrieves current date
                    var principalAmount = frm.doc.principal;
                    var loanPurpose = frm.doc.loan_purpose;
                    var interestRate = frm.doc.loan_interest;
                    var collection_fees = frm.doc.collection_fees;
                    var loanPeriod = frm.doc.loan_tenure;
                    var earlySettlementCharge  = "1%";
                    var payment_intervals = frm.doc.payment_intervals;
                    var grace_period_on_disbursment = frm.doc.grace_period_on_disbursment;
                    var cashCollateral = "25% of the principal loan sum";
                    var guarantors = "NABUUMA SAFINA, MUTUMBA FAHAD, and NSAMBA BRIAN";
                    var phoneNumber = frm.doc.mobile_contacts  // Default phone number
                
                            const branch = frm.doc.branch; // Assuming the branch information is available in frm.doc
                
                            let reportUrl = '';
                            if (statementType === '1') {
                                // Loan Statement report URL
                                reportUrl = `${window.location.origin}/app/loan-statement3?name=${name}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&payment_intervals=${payment_intervals}&grace_period_on_disbursment=${grace_period_on_disbursment}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`;
                                window.open(reportUrl, '_blank');
                                d.hide();
                            } else if (statementType === '2') {
                                // Loan Statement 2 URL
                                reportUrl = `${window.location.origin}/app/query-report/Loan%20Statement-MG?branch=${branch}&loan=${refNo}`;
                                window.open(reportUrl, '_blank');
                                d.hide();
                            }else{
                                alert("Choose Loan Statement Type");
                            }
                
                            // Open the report in a new tab
                          
                        }
                    });
                
                    d.show();
                }, __('Load Statement'));
            }else if(payment_intervals=="Months"){
                frm.add_custom_button(__('Select Statement'), () => {
                    let d = new frappe.ui.Dialog({
                        title: __('Select Statement'),
                        fields: [
                            {
                                label: __('Statement Type'),
                                fieldname: 'statement_type',
                                fieldtype: 'Select',
                                options: [
                               
                                 
                                    { 'value': '2', 'label': __('Loan Statement ') }
                                ],
                                default: '2',
                            },
                        ],
                        primary_action_label: __('Generate'),
                        primary_action(values) {
                            const statementType = values.statement_type;
                                var name = frm.doc.client_name;
                    var refNo = frm.doc.name; // Replace with dynamic reference number
                    var loanApprovalDate = frm.doc.creation; // Assuming getCurrentDate() retrieves current date
                    var principalAmount = frm.doc.principal;
                    var loanPurpose = frm.doc.loan_purpose;
                    var interestRate = frm.doc.loan_interest;
                    var collection_fees = frm.doc.collection_fees;
                    var loanPeriod = frm.doc.loan_tenure;
                    var earlySettlementCharge  = "1%";
                    var payment_intervals = frm.doc.payment_intervals;
                    var grace_period_on_disbursment = frm.doc.grace_period_on_disbursment;
                    var cashCollateral = "25% of the principal loan sum";
                    var guarantors = "NABUUMA SAFINA, MUTUMBA FAHAD, and NSAMBA BRIAN";
                    var phoneNumber = frm.doc.mobile_contacts  // Default phone number
                
                            const branch = frm.doc.branch; // Assuming the branch information is available in frm.doc
                
                            let reportUrl = '';
                            if (statementType === '1') {
                                // Loan Statement report URL
                                reportUrl = `${window.location.origin}/app/loan-statement3?name=${name}&collection_fees=${collection_fees}&refNo=${refNo}&loanApprovalDate=${loanApprovalDate}&principalAmount=${principalAmount}&loanPurpose=${loanPurpose}&interestRate=${interestRate}&loanPeriod=${loanPeriod}&payment_intervals=${payment_intervals}&grace_period_on_disbursment=${grace_period_on_disbursment}&earlySettlementCharge=${earlySettlementCharge}&cashCollateral=${cashCollateral}&guarantors=${guarantors}&phoneNumber=${phoneNumber}`;
                                window.open(reportUrl, '_blank');
                                d.hide();
                            } else if (statementType === '2') {
                                // Loan Statement 2 URL
                                reportUrl = `${window.location.origin}/app/query-report/Loan%20Statement-W?branch=${branch}&loan=${refNo}`;
                                window.open(reportUrl, '_blank');
                                d.hide();
                            }else{
                                alert("Choose Loan Statement Type");
                            }
                
                            // Open the report in a new tab
                          
                        }
                    });
                
                    d.show();
                }, __('Load Statement'));
            }
        }

            
            

            frm.add_custom_button(__('Freeze  Money'), function() {
                process_guarantors(frm, true);
            });
    
            // Button to Unfreeze Guarantor Money
            frm.add_custom_button(__('Unfreeze  Money'), function() {
                process_guarantors(frm, false);
            });

        }
        frm.set_query("guarantor_name", 'guarantors', function (){
             return {
                 "filters": [
                     // ["active", "=", "1"],
                     ["docstatus", "=", 1]
                 ]
             }
         });
 
         frappe.call({
            method: 'mfis.clients.get_filtered_clients',
            callback: function(r) {
                if (r.message) {
                    // Set the query for the link field to only show the filtered clients
                    frm.set_query('clients', function() {
                        return {
                            filters: [
                                ['name', 'in', r.message]
                            ]
                        };
                    });
                }
            }
        });

     
        
},
    onload: function(frm) {

        frm.fields_dict['guarantors'].grid.get_field('client').get_query = function(doc, cdt, cdn) {
            return {
                filters: {
                    branch: frm.doc.branch
                }
            };
        };

        frm.set_query('loan_portfolio', () => {
            return {
                filters: {
                    'roles': 'Credit Officer'
                }
            };
        });

        frm.set_query("guarantor_name", function(doc, cdt, cdn) {
            return {
                query: "mfis.clients.get_clients_loan",
                txt: frm.doc.clients,  // Example of passing arguments; adjust as needed
                doctype: "Savings Account",
                ignore_user_permissions: 0,
                reference_doctype: "Loan Application Plus"
            };
        });

        
        

}, loan_type: function(frm) {
    if (frm.doc.loan_type) {
        frappe.db.get_value('Loan Product', frm.doc.loan_type, 'auto_disburse', (r) => {
            if (r && r.auto_disburse) {
                // If is_fixed is true, set filter for another_field_name to show records where is_check is true
                frappe.call({
                    method: 'mfis.clients.get_filtered_clients',
                    callback: function(r) {
                        if (r.message) {
                            // Set the query for the link field to only show the filtered clients
                            frm.set_query('clients', function() {
                                return {
                                    filters: [
                                        ['name', 'in', r.message]
                                    ]
                                };
                            });
                        }
                    }
                });

            } else {
                // If is_fixed is false, clear the filter for another_field_name
              frappe.call({
            method: 'mfis.clients.get_filtered_clients',
            callback: function(r) {
                if (r.message) {
                    // Set the query for the link field to only show the filtered clients
                    frm.set_query('clients', function() {
                        return {
                            filters: [
                                ['name', 'in', r.message]
                            ]
                        };
                    });
                }
            }
        });
                
            }
        });
    } else {
        // If your_field_name is not selected, clear the filter for another_field_name
        frappe.call({
            method: 'mfis.clients.get_filtered_clients',
            callback: function(r) {
                if (r.message) {
                    // Set the query for the link field to only show the filtered clients
                    frm.set_query('clients', function() {
                        return {
                            filters: [
                                ['name', 'in', r.message]
                            ]
                        };
                    });
                }
            }
        });
        
    }
    
}  , autopopulate_child_table: function(frm) {
        var denominations = [50000, 20000];
        var amount = frm.doc.approved_principle;

        if (amount < 1) {
            frm.clear_table('guarantors');
            denominations.forEach(function(denomination) {
                var qty_def = 0;
                var row = frappe.model.add_child(frm.doc, 'guarantors');
                row.amount = amount;
                
            });
            frm.refresh_field('guarantors');
        }
    },autopopulate_child_table2: function(frm) {
        var denominations = [50000];

        if (denominations.length > 0) {
            frm.clear_table('nxr');
            denominations.forEach(function(denomination) {
                var qty_def = "";
                var row = frappe.model.add_child(frm.doc, 'nxr');
                row.client = qty_def;
                
            });
            frm.refresh_field('nxr');
        }
    },   autopopulate_child_table3: function(frm) {
        frappe.call({
            method: 'frappe.client.get_list',
            args: {
                doctype: 'Loan Application Plus',
                filters: {
                    clients: frm.doc.clients
                },
                fields: ['name', 'creation', 'loan_tenure', 'loan_interest_expected', 'principal', 'status','approved_principle'] 
            },
            callback: function(r) {
                console.log(r.message); // Log the message to inspect its structure
               
                if (r.message && Array.isArray(r.message) && r.message.length > 0) {
                    frm.clear_table('cycles');
                    r.message.forEach(function(loan_detail) {
                        var row = frappe.model.add_child(frm.doc, 'cycles');
                     
                        // Assuming loan_detail.creation is the start date
                        var startDate = new Date(loan_detail.creation);
                        var endDate = new Date(startDate);
        
                        // Loan tenure is in days, so add the loan_tenure to the startDate
                        endDate.setDate(endDate.getDate() + loan_detail.loan_tenure);
                        var dater  = startDate.toISOString().split('T')[0]+"->"+endDate.toISOString().split('T')[0];
        
                        // Populate the fields in the child table based on the provided field names
                        row.loan = loan_detail.name; // Loan
                        row.date = dater; // Date (end date)
                        if(loan_detail.principal==0){
                            row.amount = loan_detail.approved_principle;
                        }else{
                            row.amount = loan_detail.principal;
                        }
                         // Amount
                        row.interest = loan_detail.loan_interest_expected; // Interest
                        row.status = loan_detail.status; // Status
        
                        // Add more fields as necessary
                    });
                    frm.refresh_field('cycles');
                } else {
                    
                }
            }
        });
    },autopopulate_child_table4: function(frm) {
        // Fetch all 'Calender Settings' records
        frappe.call({
            method: 'frappe.client.get_list',
            args: {
                doctype: 'Calender Settings',
                fields: ['name'],  // Fetch only the names of the records
                limit_page_length: 1000  // Adjust based on the expected number of records
            },
            callback: function(r) {
                console.log('Fetched Calender Settings:', r.message); // Log fetched data
    
                if (r.message && Array.isArray(r.message) && r.message.length > 0) {
                    let allNoWorkingDays2 = [];
    
                    // Fetch 'No Working Days2' data from each 'Calender Settings' record
                    let fetchPromises = r.message.map(function(calendarRecord) {
                        return frappe.call({
                            method: 'frappe.client.get',
                            args: {
                                doctype: 'Calender Settings',
                                name: calendarRecord.name
                            },
                            callback: function(res) {
                               
                                if (res.message && res.message.skipped_type) {
                                    // Collect all 'No Working Days2' records
                                    allNoWorkingDays2 = allNoWorkingDays2.concat(res.message.skipped_type);
                                }
                            }
                        });
                    });
    
                    // Wait for all fetches to complete
                    Promise.all(fetchPromises).then(function() {
                        console.log('Aggregated No Working Days2 data:', allNoWorkingDays2); // Log aggregated data
    
                        // After all data is fetched, populate the child table
                        frm.clear_table('calendar_settings');  // Adjust this field if necessary
    
                        if (allNoWorkingDays2.length > 0) {
                            allNoWorkingDays2.forEach(function(child_record) {
                                let row = frappe.model.add_child(frm.doc, 'calendar_settings');  // Adjust this field if necessary
                                row.date = child_record.date;
                                row.day = child_record.day;
                                row.skipped_type = child_record.skipped_type;  // Ensure this field matches your schema
                            });
    
                            // Refresh the 'calendar_settings' child table to reflect changes
                            frm.refresh_field('calendar_settings');
                        } else {
                            frappe.msgprint(__('No records found in the child table.'));
                        }
                    });
                } else {
                    frappe.msgprint(__('No Day Is Skipped In Running Calender'));
                }
            },
            error: function(err) {
                console.error("An error occurred during the fetch:", err);
                frappe.msgprint(__('An error occurred while fetching data from the parent document.'));
            }
        });
    }
    
    

});


function update_guarantors_amount(frm) {
    var table_length = frm.doc.guarantors.length;

    if (table_length > 0) {
        var amount = frm.doc.approved_principle;

        frm.doc.guarantors.forEach(function(row) {
            frappe.model.set_value(row.doctype, row.name, 'amount', amount);
        });

        frm.refresh_field('guarantors');
    }
}

async function process_guarantors(frm, freeze) {
    try {
        // Step 1: Fetch savings accounts for each guarantor
        let fetchPromises = frm.doc.guarantors.map(async (row) => {
            try {
                // Fetch all savings accounts owned by the guarantor
                let accounts = await frappe.db.get_list("Savings Account", {
                    filters: { client: row.client },
                    fields: ["name", "balance_derived", "client_name", "frozen_amount"],  // Added client_name field
                });

                // Initialize account options with a default "empty" option
                let accountOptions = [{ label: "No accounts available", value: "" }];
                let isRequired = false;

                if (accounts && accounts.length > 0) {
                    // Populate the options with fetched accounts
                    accountOptions = accounts.map((acc) => ({
                        label: `${acc.name} (Balance: ${acc.balance_derived})`,
                        value: acc.name,
                    }));
                    isRequired = true; // Make the select field required if accounts are available
                } else {
                    frappe.msgprint(__('No savings accounts found for client: {0}', [row.client]));
                }

                // Assume client_name is consistent across accounts for the same client
                const clientName = accounts.length > 0 ? accounts[0].client_name : row.client;

                // Create the fields for the prompt
                return [
                    {
                        label: `Select Account for ${clientName} - (${row.client})`, // Updated title format
                        fieldname: `select_account_${row.client}`,
                        fieldtype: 'Select',
                        options: accountOptions,
                        reqd: isRequired, // Dynamically set the required field based on account availability
                    },
                    {
                        label: freeze 
                            ? `Amount to Freeze for ${clientName} - (${row.client})`
                            : `Amount to Unfreeze for ${clientName} - (${row.client})`,
                        fieldname: `amount_${row.client}`,
                        fieldtype: 'Currency',
                        default: freeze ? 0 : 0,  // Default amount is 0 if no account is selected
                        reqd: true
                    }
                ];
            } catch (err) {
                console.error(`Error fetching savings accounts for client ${row.client}:`, err);
                frappe.msgprint(__('Error fetching savings accounts for client: {0}', [row.client]));
                throw err;
            }
        });

        if (freeze) {
            fetchPromises.push(Promise.resolve({
                label: 'Reason for Freezing',
                fieldname: 'reason',
                fieldtype: 'Small Text',
                default: '',
                reqd: true
            }));
        }

        let fields = (await Promise.all(fetchPromises)).flat();

        // Step 2: Prompt user with dynamic fields to select accounts and enter amounts
        frappe.prompt(fields, async (values) => {
            try {
                let promises = frm.doc.guarantors.map(async (row) => {
                    let selectedAccount = values[`select_account_${row.client}`];
                    let amount = values[`amount_${row.client}`];

                    if (!selectedAccount) {
                        frappe.msgprint(__('Please select an account for {0}', [row.client]));
                        return;
                    }

                    try {
                        let { message: { frozen_amount: bal = 0 } } = await frappe.db.get_value('Savings Account', selectedAccount, 'frozen_amount');
                        let { message: { loan_freeze_reason: rr = '' } } = await frappe.db.get_value('Savings Account', selectedAccount, 'loan_freeze_reason');

                        if (freeze) {
                            // Freeze the transaction
                            let response = await frappe.call({
                                method: 'mfis.clients.update_transaction3',
                                args: {
                                    docer: 'Savings Account',
                                    docname: selectedAccount,
                                    amount: amount,
                                    reason: values.reason
                                }
                            });

                            if (!response.exc) {
                                frappe.msgprint(__('Transaction frozen successfully for account: {0}', [selectedAccount]));
                            } else {
                                frappe.msgprint(__('Error freezing transaction for account: {0}', [selectedAccount]));
                            }
                        } else {
                            // Unfreeze the transaction
                            let newBal = Math.max(0, bal - amount);

                            let response = await frappe.call({
                                method: 'mfis.clients.update_transaction3',
                                args: {
                                    docer: 'Savings Account',
                                    docname: selectedAccount,
                                    amount: newBal,
                                    reason: rr
                                }
                            });

                            if (!response.exc) {
                                frappe.msgprint(__('Transaction unfrozen successfully for account: {0}', [selectedAccount]));
                            } else {
                                frappe.msgprint(__('Error unfreezing transaction for account: {0}', [selectedAccount]));
                            }
                        }
                    } catch (err) {
                        frappe.msgprint(__('Error processing Savings Account: {0}', [selectedAccount]));
                        console.error(`Error processing Savings Account ${selectedAccount}:`, err);
                        throw err;
                    }
                });

                await Promise.all(promises);
                frappe.msgprint(__('All guarantor updates processed successfully.'));
            } catch (err) {
                frappe.msgprint(__('Error processing one or more guarantors.'));
                console.error('Error processing guarantors:', err);
            }
        }, __('Freeze/Unfreeze Amounts for Guarantors'), __('Submit'));

    } catch (err) {
        frappe.msgprint(__('Error initializing the process.'));
        console.error('Error initializing process_guarantors:', err);
    }
}
