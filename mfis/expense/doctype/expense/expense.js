// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Expense', {
	refresh: function(frm) {
		if(frm.doc.is_paid == 0){
			frm.add_custom_button('Mark Paid', () => {
				let d = new frappe.ui.Dialog({
					title: 'Mark Expense Paid',
					fields: [
						{
							label: "Expense",
							fieldname: "expense",
							fieldtype: 'Link',
							options: "Expense",
							read_only: 1,
							default: frm.doc.name
						},
						{
                            label: 'Expense Approver',
                            fieldname: 'expense_approver',
                            fieldtype: 'Link',
                            options: "Employee",
							reqd: 1
                        },
						{
						   fieldname: "payment_mode",
						   fieldtype: "Link",
						   label: "Payment Mode",
						   options: "Banking Account",
							reqd: 1
						}

					],
					primary_action_label: 'Submit',
					primary_action(values) {

						frappe.call({
							method: "mfis.expense.doctype.expense.expense.mark_paid",
							args: values,
							freeze: true,
							btn: $('.primary-action'),
							callback: (r) => {
								frappe.show_alert({
									message: "Marked as paid",
									indicator: "green"
								})
							},
							error: (r) => {
                                frappe.throw('Something went wrong, try again')
                            }
						})

                        d.hide();
                    }
				})
				d.show()
            })
		}
	},
	calculate_grand_total: function(frm) {
		var grand_total = 0
		$.each((frm.doc.expenses || []), function(i, d) {
			grand_total += d.amount;
		});
		frm.set_value("grand_total", grand_total);
		frm.refresh_fields();
	},
	onload: function (frm){
		frm.set_query("payable_account", function() {
			return {
				filters: {
					"report_type": "Balance Sheet",
					"account_type": "Payable",
					"branch": frm.doc.branch,
					"is_group": 0
				}
			};
		});

	}
});

frappe.ui.form.on('Expense Detail', {
	expense_type: function(frm, cdt, cdn) {
		var d = locals[cdt][cdn];
		if (!frm.doc.branch) {
			d.expense_type = "";
			frappe.msgprint(__("Please set the branch"));
			this.frm.refresh_fields();
			return;
		}

		if(!d.expense_type) {
			return;
		}
		return frappe.call({
			method: "mfis.expense.doctype.expense.expense.get_expense_claim_account_and_cost_center",
			args: {
				"expense_claim_type": d.expense_type,
				"branch": frm.doc.branch
			},
			callback: function(r) {
				if (r.message) {
					d.default_account = r.message.account;
					d.cost_center = r.message.cost_center;
				}
			}
		});
	},
	rate: function(frm, cdt, cdn) {
		var child = locals[cdt][cdn];
		var amount = child.rate * child.quantity
		frappe.model.set_value(cdt, cdn, 'amount', amount);
	},
	quantity: function(frm, cdt, cdn) {
		var child = locals[cdt][cdn];
		var amount = child.rate * child.quantity
		frappe.model.set_value(cdt, cdn, 'amount', amount);
	},

	amount: function(frm, cdt, cdn) {
		frm.trigger("calculate_grand_total");
	}

})