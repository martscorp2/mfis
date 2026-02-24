// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.query_reports["Collection Sheet"] = {
	"filters": [
		{
			"fieldname": "branch",
			"label": __("Branch"),
			"fieldtype": "Link",
			"options": "Branch",
			"default": frappe.defaults.get_user_default("Branch"),
			"reqd": 1
		},
		{
			"fieldname": "from_date",
			"label": __("From Date"),
			"fieldtype": "Date",
			"default": frappe.datetime.get_today(),
		},
		{
			"fieldname": "to_date",
			"label": __("To Date"),
			"fieldtype": "Date",
			"default": frappe.datetime.get_today(),
		},
		{
			"fieldname": "loan_officer",
			"label": __("Loan Officer"),
			"fieldtype": "Link",
			"options": "Employee"
		},
		{
			"fieldname": "loan_product",
			"label": __("Loan Product"),
			"fieldtype": "Link",
			"options": "Loan Product"
		},
		{
			"fieldname": "is_paid",
			"label": __("Is Paid"),
			"fieldtype": "Select",
			"options": ["", "Yes", "No"]
		}
	]
};
