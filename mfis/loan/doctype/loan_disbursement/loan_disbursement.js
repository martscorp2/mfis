frappe.ui.form.on('Loan Disbursement', {
    refresh: async function(frm) {
        // Get the list of loans already used in other 'Loan Disbursement' records
        let disbursed_loans = await frappe.db.get_list('Loan Disbursement', {
            fields: ["loan"]
        });

        // Extract the loan IDs from the returned records
        let disbursed_loan_ids = disbursed_loans.map(d => d.loan);

        // Set a query filter for the 'loan' field
        frm.set_query("loan", function() {
            return {
                "filters": [
                    ["workflow_state", "=", "Activate Loan"], // Only show loans with 'Activate Loan' state
                    ["name", "not in", disbursed_loan_ids] // Exclude loans already used in other 'Loan Disbursement' records
                ]
            };
        });
    }
});
