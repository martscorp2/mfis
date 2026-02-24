// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.query_reports["Loan Disbursement Report"] = {
	"filters": [
		{
			"fieldname": "branch",
			"label": __("Branch"),
			"fieldtype": "Link",
			"options": "Branch",
			// "default": frappe.defaults.get_user_default("Branch"),
		},
		{
			"fieldname": "loan_officer",
			"label": __("Loan Officer"),
			"fieldtype": "Link",
			"options": "Employee"
		},
		{
			"fieldname": "loan_fund",
			"label": __("Loan Fund"),
			"fieldtype": "Link",
			"options": "Loan Fund"
		},
		{
			"fieldname": "maturity_date",
			"label": __("Maturity Date"),
			"fieldtype": "Date",
			// "default": frappe.datetime.add_months(frappe.datetime.get_today(), 3),
		},
		{
			"fieldname": "from_date",
			"label": __("From Date"),
			"fieldtype": "Date",
			"default": frappe.datetime.add_months(frappe.datetime.get_today(), -12),
			"reqd": 1
		},
		{
			"fieldname": "end_date",
			"label": __("End Date"),
			"fieldtype": "Date",
			"default": frappe.datetime.get_today(),
			"reqd": 1
		},
	]
};
