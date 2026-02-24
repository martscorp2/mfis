frappe.pages['client-loan-history--1'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Client Loan History Report',
		single_column: true
	});
}