# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe
from frappe import _



def execute(filters=None):
	columns, data = [], []

	columns = get_columns()

	data = get_data(filters)

	return columns, data

def get_data(filters):
	conditions = ""

	if filters.from_date:
		conditions += "and repayments.due_date >= %(from_date)s"

	if filters.to_date:
		conditions += " and repayments.due_date <= %(to_date)s"

	if filters.loan_officer:
		conditions += " and loan.loan_portfolio = %(loan_officer)s"

	if filters.loan_product:
		conditions += " and loans.loan_product = %(loan_product)s"

	if filters.is_paid:
		if filters.is_paid == 'Yes':
			conditions += " and repayments.total_due <= 0"
		else:
			conditions += " and repayments.total_due > 0"



	query_filters = {
		"branch": filters.branch,
		"loan_officer": filters.loan_officer,
		"loan_product": filters.loan_product,
		"from_date": filters.from_date,
        "to_date": filters.to_date,
		"is_paid": filters.is_paid
	}

	data = frappe.db.sql(
		"""
		SELECT repayments.branch as branch, repayments.loan as loan, repayments.due_date as expected_maturity_date, repayments.paid_by_date as repayment_date,
		repayments.total_due as total_due, employees.full_name as loan_officer, loan_products.product_name as loan_product, repayments.name, clients.mobile as client_mobile, 
		clients.full_name as client_name,
		(repayments.principal+repayments.interest+repayments.fees+repayments.penalties-repayments.principal_written_off_derived-repayments.interest_written_off_derived-repayments.fees_written_off_derived-repayments.penalties_written_off_derived-repayments.interest_waived_derived-repayments.fees_waived_derived-repayments.penalties_waived_derived) expected_amount
		FROM `tabLoan  Repayment Schedules` repayments
		JOIN `tabLoan Application Plus` loans on repayments.loan = loans.name
		JOIN `tabLoan Product` loan_products on loans.loan_product = loan_products.name
		JOIN `tabClient` clients on loans.client = clients.name
		LEFT JOIN tabEmployee employees on loan.loan_portfolio = employees.name
		where
			repayments.branch = %(branch)s
			AND loans.status = 'Active'
			{conditions}
		""".format(conditions=conditions),
		query_filters,
		as_dict=True
	)

	if not data:
		return None

	return data


def get_columns():
	return [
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
			"fieldname": "client_name",
			"label": _("Client"),
			"fieldtype": "Data",
			# "options": "Client",
			"width": 200,
		},
		{
			"fieldname": "client_mobile",
			"label": _("Mobile"),
			"fieldtype": "Data",
			"width": 120,
		},
		{
			"fieldname": "loan",
			"label": _("Loan"),
			"fieldtype": "Link",
			"options": "Loan",
			"width": 120,
		},
		{
			"fieldname": "loan_product",
			"label": _("Loan Product"),
			"fieldtype": "Data",
			"fieldtype": "Data",
			# "options": "Loan Product",
			"width": 120,
		},
		{
			"fieldname": "expected_maturity_date",
			"label": _("Expected Maturity Date"),
			"fieldtype": "Date",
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
		{
			"fieldname": "expected_amount",
			"label": _("Expected Amount"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "total_due",
			"label": _("Total Due"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},

	]