// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.query_reports["Arrears"] = {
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
			"fieldname": "end_date",
			"label": __("End Date"),
			"fieldtype": "Date",
			"default": frappe.datetime.get_today(),
			"reqd": 1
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
			"fieldname": "loan",
			"label": __("Loan"),
			"fieldtype": "Link",
			"options": "Loan Application Plus"
		},
	]
};
