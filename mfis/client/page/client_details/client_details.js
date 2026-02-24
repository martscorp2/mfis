frappe.pages['client-details'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Client Details',
		single_column: true
	});
}