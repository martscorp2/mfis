// Copyright (c) 2022, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Loan Application', {
	refresh: function(frm) {
	},
    client: function (frm){
        frm.set_query("client_account", function (){
            return {
                "filters" : [
                    ["client", "=", frm.doc.client],
                    ["status", "IN", ["Active", "Approved"]],
                    ["docstatus", "=", "1"],
                ]
            }
        })
    },

    onload: function (frm){
         frm.set_query("loan_product", function (){
             return {
                 "filters": [
                     ["active", "=", "1"]
                 ]
             }
         })
        frm.set_query("client", function (){
             return {
                 "filters": [
                     // ["active", "=", "1"],
                     ["docstatus", "=", 1],
                     ["branch", "=", frm.doc.branch]
                 ]
             }
         })
    }, your_field_name: function(frm) {
        if (frm.doc.your_field_name) {
            frappe.db.get_value('LinkedDoctype', frm.doc.your_field_name, 'is_fixed', (r) => {
                if (r && r.is_fixed) {
                    // If is_fixed is true, set filter for another_field_name to show records where is_check is true
                    frm.set_query('another_field_name', function() {
                        return {
                            filters: {
                                is_check: 1
                            }
                        };
                    });
                } else {
                    // If is_fixed is false, clear the filter for another_field_name
                    frm.set_query('another_field_name', function() {
                        return {};
                    });
                }
            });
        } else {
            // If your_field_name is not selected, clear the filter for another_field_name
            frm.set_query('another_field_name', function() {
                return {};
            });
        }
    }
});
