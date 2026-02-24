// Copyright (c) 2025, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Convert Guarantor To Client', {

    onload: function(frm) {
        var url_params = new URLSearchParams(window.location.search);

        // Check if 'client_name' parameter exists in the URL and set its value
        if (url_params.has('client_name')  ) {
            var clientName = decodeURIComponent(url_params.get('client_name'));
            // Assuming you want to set this value to a form field named 'client_name'
            if (frm.fields_dict['client_name']) {
                frm.set_value('client', clientName);
            }
        } else {
			if(!frm.doc.full_name){


            // Open the client_name selection popup if client_name is not in URL
            var dialog = new frappe.ui.Dialog({
                title: 'Select Guarantor',
                fields: [
                    {
                        label: 'Guarantor ',
                        fieldtype: 'Link',
                        fieldname: 'clientr',
                        options: 'Guarantors_', 
                        default: frm.doc.clientr || '',
                        reqd: 1,
                        get_query: function() {
                            return {
                                filters: {  } // Optional filter for active clients
                            };
                        }
                    }
                ],
                primary_action_label: __('Submit'),
                primary_action: function() {
                    var client_name = dialog.fields_dict.clientr.value;
                    if (client_name) {
                        // Set the client_name to the form
                        frm.set_value('client', client_name);

                        // Close the dialog
                        dialog.hide();

                        // Perform the necessary action to load client data (like the existing code)
                        var client_id = client_name; // Set the target client ID
                        frappe.call({
                            method: 'frappe.client.get',
                            args: {
                                doctype: 'Guarantors_', // Source Doctype
                                filters: { 'name': client_id }
                            },
                            callback: function(response) {
                                if (response.message) {
                                    var data = response.message;

                                    // 1️⃣ Fill ALL Regular Fields (No Skipped Fields)
                                    Object.keys(frm.fields_dict).forEach(function(field) {
                                        if (data.hasOwnProperty(field)) {
                                            frm.set_value(field, data[field] || ''); // Ensure fields are never empty
                                        }
                                    });

                                    // 2️⃣ Fill ALL Child Table Data Correctly
                                    Object.keys(frm.fields_dict).forEach(function(field) {
                                        if (frm.fields_dict[field].df?.fieldtype === 'Table' && Array.isArray(data[field])) {
                                            frm.clear_table(field); // Clear existing table data

                                            data[field].forEach(function(row_data) {
                                                let new_row = frm.add_child(field); // Add new row

                                                Object.keys(row_data).forEach(function(subfield) {
                                                    // Ensure proper value assignment
                                                    if (new_row.fields_dict[subfield]) { // Check if subfield exists in the child table
                                                        new_row[subfield] = Array.isArray(row_data[subfield]) ? row_data[subfield][0] : row_data[subfield] || '';
                                                    }
                                                });
                                            });

                                            frm.refresh_field(field); // Refresh table to show data
                                        }
                                    });

                                    frappe.msgprint(__('Data successfully loaded for Guarantor ID: ' + client_id));
                                } else {
                                    frappe.msgprint(__('No data found for Guarantor ID: ' + client_id));
                                }
                            }
                        });
                    } else {
                        frappe.msgprint(__('Please select a Guarantor.'));
                    }
                }
            });

            dialog.show();
           // Existing functionality for branch setting
        var current_user = frappe.session.user;
        frappe.db.get_value('Employee', { 'user': current_user }, 'branch', function(r) {
            if (r && r.branch) {
                let user_branch = r.branch;

                frm.set_value('branch', user_branch);
                frm.set_df_property('branch', 'read_only', 1);
                frm.set_query('staff_id', function() {
                    return {
                        filters: { 'branch': user_branch }
                    };
                });
            }
        });
		}}

     

       
    },

    mobile: function(frm) {
        let mobile = frm.doc.mobile;

        // Regex for +256-XXXYYYYYYY format (Ugandan numbers)
        let ugandan_phone_regex = /^\+256-\d{9}$/;

        if (mobile && !ugandan_phone_regex.test(mobile)) {
            // Show error message under the field
            frm.set_df_property('mobile', 'reqd', 1); // Add red border
            frm.set_df_property('mobile', 'description', '⚠️ Invalid format! Use +256-XXXYYYYYYY (e.g., +256-758593071)');
            frm.set_value('home_mobile', ''); // Clear home_mobile if invalid
        } else {
            // Remove error if valid
            frm.set_df_property('mobile', 'reqd', 0); // Remove required highlight
            frm.set_df_property('mobile', 'description', ''); // Clear error message
            frm.set_value('home_mobile', mobile); // Copy valid phone to home_mobile
            frm.refresh_field('home_mobile');
        }
    }
});
