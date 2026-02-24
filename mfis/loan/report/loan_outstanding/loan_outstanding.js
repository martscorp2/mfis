// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.query_reports["Loan Outstanding"] = {
	"filters": [

	]
};

frappe.require("assets/mfis/js/loan_reports.js", function (){
	frappe.query_reports["Loan Outstanding"] = $.extend({}, mfis.loan_reports);

	// frappe.query_reports["Loan Outstanding"]["filters"].splice(7);

})
