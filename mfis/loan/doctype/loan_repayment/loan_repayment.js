frappe.ui.form.on('Loan Repayment', {
    refresh: function(frm) {
        frm.set_query("loan", function() {
            return {
                "filters": [
                    ["workflow_state", "=", "Activate Loan"]
                ]
            };
        });

        if (frm.doc.status == 'Failed' || frm.doc.status == 'Pending') {
            frm.add_custom_button('Retry', () => {
                frappe.call({
                    method: "mfis.loan.doctype.loan_repayment.loan_repayment.retry_failed_repayment",
                    args: {
                        doc: frm.doc.name
                    },
                    freeze: true,
                    freeze_message: 'Retrying transaction',
                    callback: (e) => {
                        frappe.msgprint("Transaction completed successfully");
                        frm.reload();
                    },
                    error: (e) => {
                        frappe.msgprint("Something went wrong");
                    }
                });
            });
        }

        frm.fields_dict.get_total.$input.on('click', function() {
            fetch_data(frm);
        });
    },

    onload: function(frm) {

        setInterval(function() {
            if (!frm.doc.amount) {  // Check if amount is empty
                frm.set_value('created_on', frappe.datetime.now_datetime()); // Update with current date & time
                frm.refresh_field('created_on'); // Ensure UI updates
            }
        }, 1000); // 1000ms = 1 second


        frm.set_query("loan", function() {
            return {
                "filters": [
                    ["Workflow_state", "=", "Running"]
                ]
            };
        });

        if (frm.doc.status == "Pending") {
            $('.primary-action').hide();
            frm.events.autopopulate_child_table(frm);
        } else {
            $('.primary-action').show();
            frm.events.autopopulate_child_table2(frm);
        }
    },
    autopopulate_child_table2: function(frm) {// Loop through each row in the 'denominations' child table
        frm.doc.denominations.forEach(function(row) {
            // Assuming row.note is the denomination value and row.qty is the quantity
            row.total = row.note * row.qty; // Calculate and set the total
        });
        
        // Refresh the field to show the updated table on the form
        frm.refresh_field('denominations');
        
    },
    autopopulate_child_table: function(frm) {
        var denominations = [
            50000, 20000, 10000, 5000, 2000, 1000, 500, 200, 100, 50
        ];

        if (denominations.length > 0) {
            frm.clear_table('denominations');
            denominations.forEach(function(denomination) {
                var qty_def = 0;
                var row = frappe.model.add_child(frm.doc, 'denominations');
                row.note = denomination;
                row.qty = qty_def;
                row.total = denomination * qty_def;
            });
            frm.refresh_field('denominations');
        }
    }
});

function calculate_total_amount(frm) {
    var total_amount = 0;
    frm.doc.denominations.forEach(function(row) {
        total_amount += (row.qty * row.note);
    });
    frm.set_value('amount', total_amount);
    $('.primary-action').show();
}

function fetch_data(frm) {
    calculate_total_amount(frm);
}
