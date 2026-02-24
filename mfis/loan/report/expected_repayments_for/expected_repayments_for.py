# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe

from frappe import _
# import frappe


def execute(filters=None):
	columns, data = [], []

	data, totals = get_data(filters)

	columns = get_columns()

	report_summary = get_summary(totals)

	return columns, data, None, None, report_summary

def get_summary(totals=None):
	if totals is None:
		totals = {}
	return [
		{
			"value": totals.get('total_expected', 0),
			"indicator": "Green",
			"label": "Total Expected",
			"datatype": "Currency",
			"currency": "UGX"
		},
		{
			"value": totals.get('total_paid', 0),
			"indicator": "Orange",
			"label": "Total Paid",
			"datatype": "Currency",
			"currency": "UGX"
		},
		{
			"value": totals.get('difference', 0),
			"indicator": "Red",
			"label": "Outstanding",
			"datatype": "Currency",
			"currency": "UGX"
		},
	]

def get_data(filters):
	conditions = ""

	if filters.from_date:
		conditions += "and repayments.due_date >= %(from_date)s"

	if filters.to_date:
		conditions += " and repayments.due_date <= %(to_date)s"

	if filters.loan_officer:
		conditions += " and loan.loan_portfolio = %(loan_officer)s"

	if filters.loan:
		conditions += " and loans.name = %(loan)s"

	if filters.loan_product:
		conditions += " and loans.loan_product = %(loan_product)s"

	query_filters = {
		"branch": filters.branch,
		"loan_officer": filters.loan_officer,
		"loan_product": filters.loan_product,
		"from_date": filters.from_date,
		"to_date": filters.to_date,
		"loan": filters.loan,
	}

	data = frappe.db.sql(
		"""
		SELECT repayments.branch as branch, loans.name as loan, clients.full_name as client_name,
		employees.full_name as loan_officer, loans.loan_product as loan_product,
		coalesce(sum(repayments.principal - repayments.principal_written_off_derived), 0) as sum_principal, 
		coalesce(sum(repayments.interest_due - repayments.interest_written_off_derived - repayments.interest_waived_derived), 0) as interest, 
		coalesce(sum(repayments.fees - repayments.fees_written_off_derived - repayments.fees_waived_derived), 0) as fees,
		coalesce(sum(repayments.penalties - repayments.penalties_written_off_derived - repayments.penalties_waived_derived), 0) as penalties, 
		coalesce(sum(repayments.interest_repaid_derived), 0) as interest_paid, 
		coalesce(sum(repayments.principal_repaid_derived), 0) as principal_paid,
		coalesce(sum(repayments.fees_repaid_derived), 0) as fees_paid, 
		coalesce(sum(repayments.penalties_repaid_derived), 0) as penalties_paid
		FROM `tabLoan Application Plus` loans
		JOIN `tabLoan  Repayment Schedules` repayments on loans.name = repayments.loan
		JOIN tabClient clients on loans.client = clients.name
		LEFT JOIN tabEmployee employees on loan.loan_portfolio = employees.name
		WHERE 
			loans.status = 'Active'
			{conditions}
		GROUP BY loans.name
		""".format(conditions=conditions),
		query_filters,
		as_dict=True
	)

	totals = {
		"principal": 0,
		"interest": 0,
		"fees": 0,
		"penalties": 0,
		"total_expected": 0,
		"total_paid": 0,
		"difference": 0,
	}

	if not data:
		return None, totals

	cleaned_data = []

	for trans in data:
		row = trans
		trans["total_expected"] = 0
		trans["total_expected"] += trans["sum_principal"]
		trans["total_expected"] += trans["interest"]
		trans["total_expected"] += trans["fees"]
		trans["total_expected"] += trans["penalties"]

		totals["total_expected"] += trans["total_expected"]
		totals["difference"] += trans["total_expected"]

		trans["total_paid"] = 0
		trans["total_paid"] += trans["interest_paid"]
		trans["total_paid"] += trans["principal_paid"]
		trans["total_paid"] += trans["fees_paid"]
		trans["total_paid"] += trans["penalties_paid"]

		totals["total_paid"] += trans["total_paid"]
		totals["difference"] -= trans["total_paid"]

		cleaned_data.append(row)


	return cleaned_data, totals

def get_columns():
	return [
		{
			"fieldname": "client_name",
			"label": _("Client"),
			"fieldtype": "Data",
			# "options": "Client",
			"width": 200,
		},
		{
			"fieldname": "loan",
			"label": _("Loan"),
			"fieldtype": "Link",
			"options": "Loan Application Plus",
			"width": 120,
		},
		{
			"fieldname": "loan_officer",
			"label": _("Loan Officer"),
			"fieldtype": "Data",
			"width": 120,
		},
		{
			"fieldname": "currency",
			"label": _("Currency"),
			"fieldtype": "Link",
			"options": "Currency",
			"hidden": 1,
		},
		{
			"fieldname": "sum_principal",
			"label": _("Principal"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "interest",
			"label": _("Interest"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "fees",
			"label": _("Fees"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "penalties",
			"label": _("Penalties"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "total_expected",
			"label": _("Total Expected"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "principal_paid",
			"label": _("Principal Paid"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "interest_paid",
			"label": _("Interest Paid"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "fees_paid",
			"label": _("Fees Paid"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "penalties_paid",
			"label": _("Penalties Paid"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "total_paid",
			"label": _("Total Paid"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},

	]
