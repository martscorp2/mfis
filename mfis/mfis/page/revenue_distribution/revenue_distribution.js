frappe.pages['revenue-distribution'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Revenue Distribution Report',
		single_column: true
	});
}