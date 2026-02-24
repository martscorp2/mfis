frappe.ui.form.on('Flag Deposit Records', {
    refresh: function(frm) {
        // Hide the standard primary button initially
        
		if (frm.doc.transaction_type) {
          frm.page.btn_primary.show();
        } else {
           frm.page.btn_primary.hide();
        }

        // Add a custom button for searching
        frm.add_custom_button('Search Account', async function() {
            let account = frm.doc.account;
            if (!account) {
                frappe.msgprint('⚠️ Please enter an Account first.');
                return;
            }

            frappe.dom.freeze('🔍 Searching transactions...');
            let doctypes = ['Withdraw', 'Loan Repayment', 'Deposit', 'Saving Transaction'];
            let found_in = [];
            let details_summary = [];

            // Search through doctypes
            for (let dt of doctypes) {
                let result = await frappe.db.get_list(dt, {
                    filters: { name: account },
                    fields: ['name', 'amount', 'creation'],
                    limit: 1
                });

                if (result && result.length > 0) {
                    found_in.push(dt);
                    details_summary.push(`${dt}: Amount = ${result[0].amount || 0}, Created At = ${result[0].creation}`);
                }
            }

            frappe.dom.unfreeze();

            if (found_in.length === 0) {
                frappe.msgprint('❌ No transactions found for this account.');
                return;
            }

            // Show a quick summary
            frappe.msgprint(`✅ Account <b>${account}</b> found in:<br>${details_summary.join('<br>')}`);

            // Prompt to select which type to flag
            frappe.prompt([
                {
                    fieldname: 'selected_type',
                    label: 'Select Transaction Type to Flag',
                    fieldtype: 'Select',
                    options: found_in,
                    reqd: 1
                }
            ], async (values) => {
                // Save the selected type into the form field "transaction_type"
                frm.set_value('transaction_type', values.selected_type);
                frm.save();
                frappe.show_alert({
                    message: `Saved selected type: <b>${values.selected_type}</b>. You can now click Submit.`,
                    indicator: 'green'
                });

                // Show submit button now
                frm.page.btn_primary.show();
            });
        });
    },

    // On Submit - actually flag the selected transactions
    on_submit: async function(frm) {
        let account = frm.doc.account;
        let chosen = frm.doc.transaction_type;

        if (!account || !chosen) {
            frappe.throw('⚠️ Please search and select a transaction type before submitting.');
            return;
        }

        frappe.dom.freeze(`🚩 Flagging all ${chosen} transactions for account ${account}...`);

        let records = await frappe.db.get_list(chosen, {
            filters: { account: account },
            fields: ['name']
        });

        if (records.length === 0) {
            frappe.dom.unfreeze();
            frappe.msgprint(`No ${chosen} transactions found to flag.`);
            return;
        }

        for (let rec of records) {
            await frappe.db.set_value(chosen, rec.name, 'flagged', 1);
        }

        frappe.dom.unfreeze();
        frappe.msgprint(`✅ Flagged ${records.length} ${chosen} transaction(s) successfully.`);
    }
});
