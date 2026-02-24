frappe.pages['savings-analysis-rep'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Savings Analysis Report',
		single_column: true
	});
}