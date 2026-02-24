frappe.ui.form.on('Payment II', {
    refresh: function(frm) {
		let randomNumber = generateRandomNumber();
		frm.set_value("payment_mode", randomNumber);
        // Bind the click event to 'get_total' button to calculate total amount
        frm.fields_dict.get_total.$input.on('click', function() {
            calculate_total_amount(frm);
        });
    },

    onload: function(frm) {
        // Generate a random number on form load and set it to 'payment_mode'
     
			let randomNumber = generateRandomNumber();
			frm.set_value("payment_mode", randomNumber);
        // Add a total_cost field to the main form if it doesn't exist
        add_total_cost_field(frm);

        // Add event listeners to update total cost when 'qty' or 'unit' fields change
        frm.fields_dict['expenses'].grid.get_field('qty').$input.on('change', function() {
            update_total_cost(frm);
        });
        frm.fields_dict['expenses'].grid.get_field('unit').$input.on('change', function() {
            update_total_cost(frm);
        });
    },

    employee_name: function(frm) {
        // Fetch user branch accounts and set the query dynamically
        get_user_branch_accounts(function(accounts) {
            // Additional logic can go here if necessary
        }, frm);
    }
});

function generateRandomNumber() {
    // Get current time in milliseconds
    let now = new Date().getTime();
    
    // Use the last 8 digits of the milliseconds as the random number
    let randomNumber = now % 100000000; // Get the last 8 digits
    // Ensure it's 8 digits (pad with leading zeros if necessary)
    return String(randomNumber).padStart(8, '0');
}

function calculate_total_amount(frm) {
    var total_amount = 0;
    frm.clear_table('payment_analysis_dimension');
    frm.doc.expenses.forEach(function(row) {
        total_amount += (row.qty * row.cost);
        var new_row = frm.add_child('payment_analysis_dimension');
        new_row.desc = row.description;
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
                frm.set_value('amount_in_words', response.message + " Shillings Only");
            } else {
                console.error("Error:", response);
            }
        }
    });
}
