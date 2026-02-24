// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.require("assets/mfis/js/loan_reports.js", function (){
	frappe.query_reports["Loan Deposit"] = $.extend({}, mfis.loan_reports);

	frappe.query_reports["Loan Deposit"]["filters"].splice(-2);

})

