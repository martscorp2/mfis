frappe.pages['expected-loan-repaym'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Expected Loan Repayment',
		single_column: true
	});
}