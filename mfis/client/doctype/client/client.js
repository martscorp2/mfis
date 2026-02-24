// Copyright (c) 2022, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Client', {
    onload: function(frm) {

        

        var current_user = frappe.session.user;
		frappe.db.get_value('Employee', { 'user': current_user }, 'branch', function(r) {
            if (r && r.branch) {
                let user_branch = r.branch;
                
				frm.set_value('branch', user_branch);
                frm.set_df_property('branch', 'read_only', 1);
             

            } });

        if(frm.doc.status === 'Pending' && frm.doc.mobile.length < 1 ){
            frm.events.autopopulate_child_table(frm);
        }
    },   mobile: function(frm) {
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
    },
    refresh: function(frm) {
       
    
            const current_user = frappe.session.user;

        frappe.db.get_value("Employee", { user: current_user }, ["name", "roles"])
    .then(res => {

        if (!res.message || !res.message.roles) return;

        const role = res.message.roles.toLowerCase();
        // alert(role);

        if (role === "supervisor") {

            frm.add_custom_button('Change Officer', () => {
            let d = new frappe.ui.Dialog({
                title: 'Change Officer',
                fields: [
                    {
                        label: 'Choose Officer',
                        fieldname: 'staff_id',
                        fieldtype: 'Link',
                        default: frm.doc.staff_id,
                        options: 'Employee',
                        get_query: () => {
                            return {
                                filters: {
                                    'account': ['!=', ''],
                                    'roles': 'Agent'
                                }
                            };
                        }
                    },
                    {
                        label: 'Choose Account',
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
                        method: 'mfis.client.doctype.client.client.change_officer',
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
        }, 'Attach To');

     
    }else if (role === "sales officer"){
            if(frm.doc.docstatus==1){
               
    frm.add_custom_button('Create New Savings Account', () => {
                frappe.new_doc("Savings Account", {
                    "client_type": "Client",
                    "client": frm.doc.name,
                });
            }, 'Open Savings Account');


        }
    }

});





     
        
           
            
            
            
            

        // Add 'Change Officer' button

    },
    
    // Function to populate child table based on predefined denominations
    autopopulate_child_table: function(frm) {
        // Sample denominations data
        var denominations = [
            "Residential",
            "Work",
        ];

        if (denominations.length > 0) {
            // Clear existing rows
            frm.clear_table('addresses');

            denominations.forEach(function(denomination) {
                var row = frappe.model.add_child(frm.doc, 'addresses');
                row.address_type = denomination; // Add denomination to row
            });

            // Refresh the form
            frm.refresh_field('addresses');
        }
    },

    // Filter divisions based on the selected district
    district: function(frm) {
        frm.set_value("divisions", "");  // Clear divisions when district changes
        frm.set_value("sub_county", "");  // Clear sub_county when district changes
        frm.set_value("parish", "");  // Clear parish when district changes
        frm.set_value("village", "");  // Clear village when district changes

        if (frm.doc.district) {
            frappe.call({
                method: "frappe.client.get_list",
                args: {
                    doctype: "Division II",  // Corrected doctype for divisions
                    filters: {
                        "district": frm.doc.district  // Filter Divisions by District
                    },
                    fields: ["name"]
                },
                callback: function(r) {
                    frm.set_query("divisions", function() {
                        return {
                            filters: [["Division II", "district", "=", frm.doc.district]]
                        };
                    });
                }
            });
        }
    },

    // Filter sub_county based on the selected division
    divisions: function(frm) {
        frm.set_value("sub_county", "");  // Clear sub_county when divisions changes
        frm.set_value("parish", "");  // Clear parish when divisions changes
        frm.set_value("village", "");  // Clear village when divisions changes

        if (frm.doc.divisions) {
            frappe.call({
                method: "frappe.client.get_list",
                args: {
                    doctype: "Sub County II",  // Corrected doctype for sub_county
                    filters: {
                        "district": frm.doc.divisions  // Filter Sub Counties by Division
                    },
                    fields: ["name"]
                },
                callback: function(r) {
                    frm.set_query("sub_county", function() {
                        return {
                            filters: [["Sub County II", "district", "=", frm.doc.divisions]]
                        };
                    });
                }
            });
        }
    },

    // Filter parishes based on the selected sub_county
    sub_county: function(frm) {
        frm.set_value("parish", "");  // Clear parish when sub_county changes
        frm.set_value("village", "");  // Clear village when sub_county changes

        if (frm.doc.sub_county) {
            frappe.call({
                method: "frappe.client.get_list",
                args: {
                    doctype: "Parish II",  // Corrected doctype for parishes
                    filters: {
                        "division": frm.doc.sub_county  // Filter Parishes by Sub County
                    },
                    fields: ["name"]
                },
                callback: function(r) {
                    frm.set_query("parish", function() {
                        return {
                            filters: [["Parish II", "division", "=", frm.doc.sub_county]]
                        };
                    });
                }
            });
        }
    },

    // Filter villages based on the selected parish
    parish: function(frm) {
        frm.set_value("village", "");  // Clear village when parish changes

        if (frm.doc.parish) {
            frappe.call({
                method: "frappe.client.get_list",
                args: {
                    doctype: "Village II",  // Corrected doctype for villages
                    filters: {
                        "division": frm.doc.parish  // Filter Villages by Parish
                    },
                    fields: ["name"]
                },
                callback: function(r) {
                    frm.set_query("village", function() {
                        return {
                            filters: [["Village II", "division", "=", frm.doc.parish]]
                        };
                    });
                }
            });
        }
    }

    ,district2: function(frm) {
      frm.set_value("divisions2", "");  // Clear divisions when district changes
      frm.set_value("subcounty2", "");  // Clear sub_county when district changes
      frm.set_value("parish2", "");  // Clear parish when district changes
      frm.set_value("village2", "");  // Clear village when district changes

      if (frm.doc.district2) {
          frappe.call({
              method: "frappe.client.get_list",
              args: {
                  doctype: "Division II",  // Corrected doctype for divisions
                  filters: {
                      "district": frm.doc.district2  // Filter Divisions by District
                  },
                  fields: ["name"]
              },
              callback: function(r) {
                  frm.set_query("divisions2", function() {
                      return {
                          filters: [["Division II", "district", "=", frm.doc.district2]]
                      };
                  });
              }
          });
      }
  },

  // Filter sub_county based on the selected division
  divisions2: function(frm) {
      frm.set_value("subcounty2", "");  // Clear sub_county when divisions changes
      frm.set_value("parish2", "");  // Clear parish when divisions changes
      frm.set_value("village2", "");  // Clear village when divisions changes

      if (frm.doc.divisions2) {
          frappe.call({
              method: "frappe.client.get_list",
              args: {
                  doctype: "Sub County II",  // Corrected doctype for sub_county
                  filters: {
                      "district": frm.doc.divisions2  // Filter Sub Counties by Division
                  },
                  fields: ["name"]
              },
              callback: function(r) {
                  frm.set_query("subcounty2", function() {
                      return {
                          filters: [["Sub County II", "district", "=", frm.doc.divisions2]]
                      };
                  });
              }
          });
      }
  },

  // Filter parishes based on the selected sub_county
  subcounty2: function(frm) {
      frm.set_value("parish2", "");  // Clear parish when sub_county changes
      frm.set_value("village2", "");  // Clear village when sub_county changes

      if (frm.doc.subcounty2) {
          frappe.call({
              method: "frappe.client.get_list",
              args: {
                  doctype: "Parish II",  // Corrected doctype for parishes
                  filters: {
                      "division": frm.doc.subcounty2  // Filter Parishes by Sub County
                  },
                  fields: ["name"]
              },
              callback: function(r) {
                  frm.set_query("parish2", function() {
                      return {
                          filters: [["Parish II", "division", "=", frm.doc.subcounty2]]
                      };
                  });
              }
          });
      }
  },

  // Filter villages based on the selected parish
  parish2: function(frm) {
      frm.set_value("village2", "");  // Clear village when parish changes

      if (frm.doc.parish2) {
          frappe.call({
              method: "frappe.client.get_list",
              args: {
                  doctype: "Village II",  // Corrected doctype for villages
                  filters: {
                      "division": frm.doc.parish2  // Filter Villages by Parish
                  },
                  fields: ["name"]
              },
              callback: function(r) {
                  frm.set_query("village2", function() {
                      return {
                          filters: [["Village II", "division", "=", frm.doc.parish2]]
                      };
                  });
              }
          });
      }
  }



    
});
