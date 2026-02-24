# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe

from frappe import _
# import frappe


def execute(filters=None):
	columns, data = [], []

	columns = get_columns()

	data, total = get_data(filters)

	report_summary = get_summary(total)

	return columns, data, None, None, report_summary


def get_summary(total):
	if total is None:
		total = 0
	return [
		{
			"value": total,
			"indicator": "Green",
			"label": "Total Paid",
			"datatype": "Currency",
			"currency": "UGX"
		}
	]


def get_data(filters):
	conditions = ""

	if filters.from_date:
		conditions += "and transactions.created_on >= %(from_date)s"

	if filters.to_date:
		conditions += " and transactions.created_on <= %(to_date)s"

	if filters.loan_officer:
		conditions += " and loan.loan_portfolio= %(loan_officer)s"

	if filters.loan_product:
		conditions += " and loans.loan_product = %(loan_product)s"

	if filters.loan:
		conditions += " and transactions.loan = %(loan)s"

	query_filters = {
		"branch": filters.branch,
		"loan_officer": filters.loan_officer,
		"loan_product": filters.loan_product,
		"from_date": filters.from_date,
		"to_date": filters.to_date,
		"loan": filters.loan
	}
	repayment_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Repayment"})

	data = frappe.db.sql(
		"""
		SELECT clients.full_name as client_name, employees.full_name as loan_officer, transactions.branch as branch, transactions.name, 
		transactions.principal_repaid_derived as principal, transactions.interest_repaid_derived as interest, transactions.fees_repaid_derived as fees, 
		transactions.penalties_repaid_derived as penalties, transactions.loan as loan, transactions.amount as total, transactions.created_on as repayment_date
		FROM `tabLoan Transaction2` transactions
		JOIN `tabLoan Application Plus` loans on loans.name = transactions.loan
		JOIN tabClient clients on clients.name = loans.client
		LEFT JOIN tabEmployee employees on loan.loan_portfolio = employees.name
		LEFT JOIN `tabLoan Transaction Type` transaction_type on transactions.transaction_type = transaction_type.name
		WHERE 
			transactions.transaction_type = {repay_type}
			{conditions}
		""".format(conditions=conditions, repay_type=repayment_type),
		query_filters,
		as_dict=True
	)

	total = 0



	if not data:
		return None, total

	for trans in data:
		total += trans.get('total')

	return data, total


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
			"options": "Loan",
			"width": 120,
		},
		{
			"fieldname": "loan_officer",
			"label": _("Loan Officer"),
			"fieldtype": "Data",
			"width": 120,
		},
		{
			"fieldname": "branch",
			"label": _("Branch"),
			"fieldtype": "Link",
			"options": "Branch",
			"width": 120,
		},
		{
			"fieldname": "principal",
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
			"fieldname": "total",
			"label": _("Total"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "repayment_date",
			"label": _("Repayment Date"),
			"fieldtype": "Date",
			"width": 120,
		},
		{
			"fieldname": "currency",
			"label": _("Currency"),
			"fieldtype": "Link",
			"options": "Currency",
			"hidden": 1,
		},


	]

