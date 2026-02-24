frappe.ui.form.on('Float Sell', {
    onload: function(frm) {
        // Check if the amount is greater than 0
        if (frm.doc.amount && frm.doc.amount > 0) {
            frm.remove_custom_button('Generate Total');
            $('.primary-action').hide();
            var current_user = frappe.session.user;

            // Fetch the Employee document linked to the current user
            frappe.db.get_value('Employee', { 'user': current_user }, 'name', function(r) {
                if (r && r.name) {
                    // Load the full Employee document
                    frappe.model.with_doc('Employee', r.name, function() {
                        var employee_doc = frappe.model.get_doc('Employee', r.name);
                        var current_user2 = employee_doc.account;

                        if(current_user2  == frm.doc.from_account){
                            $('.primary-action').show();
                        }
                        
                    });
                }});
            
            
           
            return; // Exit the function if the amount is greater than 0
        }

        // Autopopulate child table on form load
        $('.primary-action').hide();
       
        frm.events.autopopulate_child_table(frm);
        frm.set_value('date', frappe.datetime.now_datetime());
        frm.set_df_property('date', 'read_only', 1);
        frm.set_value('account_name', 'Vault');
        var current_user = frappe.session.user;
        // Fetch the Employee document linked to the current user
        frappe.db.get_value('Employee', { 'user': current_user }, ['name','branch','full_name'], function(r) {
          if (r && r.name) {
              // Load the full Employee document
              frappe.model.with_doc('Employee', r.name, function() {
                  var employee_doc = frappe.model.get_doc('Employee', r.name);
                  var current_user2 = employee_doc.account;

                  let user_branch = r.branch;
          
                  frm.set_value('branch', user_branch);
                  frm.set_df_property('branch', 'read_only', 1);
                  frm.set_value("created_by", r.full_name);
                

          // Define the filters separately for better readability
const branchFilter = employee_doc.branch;
const nameFilter = 'Vault'; // or any other condition you want to filter the 'name' field

// Execute the query to fetch the Banking Account
frappe.db.get_value('Banking Account', {
  name: ["like", `%${nameFilter}%`], // Check if 'name' contains "Vault"
  branch: branchFilter // Check for the specific branch
}, 'name')
  .then(response => {
      if (response.message && response.message.name) {
          // Set the 'from_account' field value if an account is found
          frm.set_value("account_name", response.message.name);

          // Check if the account matches the one from the employee_doc
          if (response.message.coa === employee_doc.account) {
              // Show the primary action button if the account matches
              $('.primary-action').show();
          }
      } else {
          // Log error if no matching account is found
          console.error("COA not found for the given branch.");
      }
  }).catch(err => {
      // Log any errors during the query execution
      console.error("Error fetching COA:", err);
  });

                  
              });
          }});
        frm.set_df_property('account_name', 'read_only', 1);
        frm.set_df_property('amount', 'read_only', 1);

        var user_email = frappe.session.user_email;

        $.ajax({
            url: window.location.origin + '/api/method/mfis.clients.search_bank_ag?keyword=' + user_email,
            type: 'GET',
            dataType: 'json',
            success: function(response) {
                var row = "";
                var data = response.message;
                if (data) {
                    $.each(data, function(index, item) {
                        frm.set_value('from_account', item.account);
                        frm.set_df_property('from_account', 'read_only', 1);
                    });
                }
            },
            error: function(xhr, status, error) {
                console.error('Error fetching data:', error);
            }
        });
    },
    autopopulate_child_table: function(frm) {
        // Sample denominations data
        var denominations = [
            50000,
            20000,
            10000,
            5000,
            2000,
            1000,
            500,
            200,
            100,
            50
        ];

        if (denominations.length > 0) {
            // Clear existing rows
            frm.clear_table('denominations');
            // Add rows to child table
            denominations.forEach(function(denomination) {
                var qty_def = 0;
                var row = frappe.model.add_child(frm.doc, 'denominations');
                row.note = denomination; // Add denomination to row
                row.qty = qty_def; // Initialize quantity to 0
                row.total = denomination * qty_def; // Initialize total to denomination value
            });
            // Refresh the form
            frm.refresh_field('denominations');
        }
    }
});

// Function to calculate total amount
function calculate_total_amount(frm) {
    var total_amount = 0;
    frm.doc.denominations.forEach(function(row) {
        total_amount += (row.qty * row.note);
    });
    frm.set_value('amount', total_amount);
    $('.primary-action').show();
}

// Add a button below the table
frappe.ui.form.on('Float Sell', {
    refresh: function(frm) {
        if (frm.doc.amount && frm.doc.amount > 0) {
       
    }else{
        frm.add_custom_button(__('Generate Total'), function() {
            // Call a function to fetch data
            fetch_data(frm);
        });
    }
}
});

// Function to fetch data
function fetch_data(frm) {
    calculate_total_amount(frm);
    // Your logic to fetch data goes here
    // frappe.msgprint('Data Updated successfully.'); // Placeholder message, replace with actual logic
}
