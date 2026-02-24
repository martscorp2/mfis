frappe.pages['loans-closer-due-dat'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Loans Closer Due date Report',
		single_column: true
	});
}