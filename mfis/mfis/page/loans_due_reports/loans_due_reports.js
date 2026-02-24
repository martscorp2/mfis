frappe.pages['loans-due-reports'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Loans Due Reports',
		single_column: true
	});
}