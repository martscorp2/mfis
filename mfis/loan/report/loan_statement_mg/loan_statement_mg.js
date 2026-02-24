// Copyright (c) 2025, Abbey and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.query_reports["Loan Statement-MG"] = {
	"filters": [

		{
			"fieldname": "branch",
			"label": __("Branch"),
			"fieldtype": "Link",
			"options": "Branch",
			"default": frappe.defaults.get_user_default("Branch"),
			"reqd": 1
		},
		// {
		//    "fieldname": "client",
		//    "fieldtype": "MultiSelectList",
		//    "label": "Client",
		//    "reqd": 1,
		//    "options": "Client",
		//    get_data: function(txt) {
		// 		return frappe.db.get_link_options('Client', txt, {
		// 			branch: frappe.query_report.get_filter_value("branch")
		// 		});
		// 	}
		// },
		{
			fieldname: "loan",
			fieldtype: "Link",
			label: "Loan",
			reqd: 1,
			options: "Loan Application Plus",
			get_query: () => {
				return {
					filters: {
						
						
					}
				};
			}
		 }
,		 
		{
			"fieldname":"from_date",
			"label": __("From Date"),
			"fieldtype": "Datetime",
			"default": frappe.datetime.add_months(frappe.datetime.get_today(), -3),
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
