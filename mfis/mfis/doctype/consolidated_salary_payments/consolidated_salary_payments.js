// Copyright (c) 2025, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Consolidated Salary Payments', {
    refresh: function(frm) {
    if (frm.doc.docstatus === 1) {
        frm.add_custom_button(__('Reverse Transaction'), function () {

            frappe.confirm(
                'This will reverse all related savings transactions. Continue?',
                function () {
                    frappe.call({
                        method: "mfis.clients.reverse_savings_transactions",
                        args: {
                            docname: frm.doc.name
                        },
                        callback: function (r) {
                            if (!r.exc) {
                                frappe.msgprint(__('Savings transactions reversed successfully'));
                            }
                        }
                    });
                }
            );

        }, __('Actions'));
    }
        
            frm.fields_dict.get_total.$input.on('click', function() {
                // Display an alert when the button is clicked
                calculate_total_amount(frm);
            });
    
         
   

        if (frm.doc.salary_data && frm.doc.salary_data.length) {
            frm.add_custom_button("Export Salary Data", function() {
                let rows = frm.doc.salary_data || [];
                if (!rows.length) {
                    frappe.msgprint("No data to export");
                    return;
                }

                // ✅ Use the actual child doctype name from the "Options" of salary_data field
                let child_doctype = "consolidate_child";   // change this if needed
                let child_meta = frappe.get_meta(child_doctype);

                if (!child_meta) {
                    frappe.msgprint(`Child doctype <b>${child_doctype}</b> not found`);
                    return;
                }

                let headers = child_meta.fields
                    .filter(df => !df.hidden && ["Data","Link","Int","Currency","Date","Datetime","Float","Percent","Small Text"].includes(df.fieldtype))
                    .map(df => df.label);

                let csv = headers.join(",") + "\n";
                rows.forEach(row => {
                    let row_data = child_meta.fields
                        .filter(df => !df.hidden && ["Data","Link","Int","Currency","Date","Datetime","Float","Percent","Small Text"].includes(df.fieldtype))
                        .map(df => {
                            let val = row[df.fieldname] || "";
                            return `"${String(val).replace(/"/g, '""')}"`;
                        });
                    csv += row_data.join(",") + "\n";
                });

                let blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
                let link = document.createElement("a");
                link.href = URL.createObjectURL(blob);
                link.download = `${frm.doctype}-${frm.docname}-salary_data.csv`;
                link.click();
            });
        }
    }
    ,
    onload: function(frm) {
     
        var current_user = frappe.session.user;

        // Fetch the Employee document linked to the current user
        frappe.db.get_value('Employee', { 'user': current_user }, 'branch', function(r) {
            if (r && r.branch) {

                frappe.db.get_value('Branch', { 'name': r.branch }, ['salary_payable', 'salary_accounts', 'expense_account', 'salary_expenses'], function(values) {
                    if (values) {
                        frm.set_value('branch', r.branch);
                        frm.set_value('salary_payable', values.salary_payable);
                        frm.set_value('salary_accounts', values.salary_accounts);
                        frm.set_value('credit', values.expense_account);
                        frm.set_value('debit', values.salary_expenses);
                    }
                });
                

                if (!frm.doc.debit || frm.doc.debit.trim() === "") {
                    $('.primary-action').hide();
                    frappe.call({
                        method: "frappe.client.get_list",
                        args: {
                            doctype: "Savings Account",
                            fields: ["client_name", "name", "client"],
                            filters: {
                                is_check: 1,
                                branch: r.branch
                            },
                            limit_page_length: 9999
                        },
                        callback: function(r) {
                            if (r.message) {
                                frm.clear_table('salary_data');
            
                                r.message.forEach(function(sa) {
                                    let row = frappe.model.add_child(frm.doc, 'salary_data');
                                    row.staff_name = sa.client_name;
                                    row.account_number = sa.name;
                                    row.net_pay_before_deductions = 0;
                                    row.narration = "August Deposit";
                                });
            
                                frm.refresh_field('salary_data');
                            }
                        }
                    });
                }else{
                    $('.primary-action').show();
                }




            }
        });
        

   

    }
    
    
});


function calculate_total_amount(frm) {
    var total_amount = 0;
    frm.doc.salary_data.forEach(function(row) {
        total_amount += (row.net_pay_before_deductions);
    });
    frm.set_value('total_amount', total_amount);
         $('.primary-action').show();
    
}