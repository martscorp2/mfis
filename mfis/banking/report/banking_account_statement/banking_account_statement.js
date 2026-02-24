// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.query_reports["Banking Account Statement"] = {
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
		   "fieldname": "account",
		   "fieldtype": "Link",
		   "label": "Account",
		   "reqd": 1,
		   "options": "Banking Account",
		   // get_query: function(txt) {
			// 	return frappe.db.get_link_options('Savings Account', txt, {
			// 		client: ['in', [frappe.query_report.get_filter_value("client")]]
			// 	});
			// }
	  	},

		{
			"fieldname":"from_date",
			"label": __("From Date"),
			"fieldtype": "Datetime",
			"default": frappe.datetime.add_months(frappe.datetime.get_today(), -12),
			"reqd": 1,
			"width": "60px"
		},

		{
			"fieldname":"to_date",
			"label": __("To Date"),
			"fieldtype": "Datetime",
			"default": frappe.datetime.get_today(),
			"reqd": 1,
			"width": "60px"
		}
	]
};
