

frappe.query_reports["Float certificate"] = {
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

	  	}
	]
};
