# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe
from frappe import _
from frappe.query_builder.functions import _sum
from frappe.utils import today, flt


# import frappe


def execute(filters=None):
	columns, data = [], []

	columns = get_columns()

	data = get_data(filters)

	return columns, data

def get_columns():
	return [
		{
			"fieldname": "loan_officer",
			"label": _("Loan Officer"),
			"fieldtype": "Data",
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
			"fieldname": "loan",
			"label": _("Loan"),
			"fieldtype": "Link",
			"options": "Loan",
			"width": 200,
		},
		{
			"fieldname": "principal_arrear",
			"label": _("Principal Not Paid"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 200,
		},
		{
			"fieldname": "interest_arrear",
			"label": _("Interest Arrear"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "installments",
			"label": _("No. Installments"),
			"fieldtype": "Int",
			"width": 120,
		},
		{
			"fieldname": "arrears_rate",
			"label": _("Arrears Rate"),
			"fieldtype": "float",
			"width": 150,
		},
		{
			"fieldname": "portfolio_at_risk",
			"label": _("Portfolio at Risk(%)"),
			"fieldtype": "float",
			"width": 200,
		},
		{
			"fieldname": "loan_loss_provision",
			"label": _("Loan Loss Provision"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 200,
		},
		{
			"fieldname": "currency",
			"label": _("Currency"),
			"fieldtype": "Link",
			"options": "Currency",
			"hidden": 1,
		},
	]

def get_data(filters=None):
	conditions = ""

	if filters.branch:
		conditions += " and loan.branch = %(branch)s"

	if filters.loan_officer:
		conditions += " and loan.loan_portfolio= %(loan_officer)s"

	if filters.loan:
		conditions += " and loan.name = %(loan)s"

	if filters.loan_product:
		conditions += " and loan.loan_product = %(loan_product)s"

	query_filters = {
		"branch": filters.branch,
		"loan_officer": filters.loan_officer,
		"loan_product": filters.loan_product,
		"today": today()
	}

	query = """
	WITH arrears_schedule 
		AS ( 
			SELECT COUNT(name) as days, loan, sum(total_due) as total_due,
			 COALESCE((SUM(principal) - SUM(principal_repaid_derived) - SUM(principal_written_off_derived)), 0) AS principal_arrear,
			 COALESCE((SUM(interest_due) - SUM(interest_repaid_derived) - SUM(interest_written_off_derived) - SUM(interest_waived_derived)), 0) AS interest_arrear,
			 COALESCE((SUM(penalties) - SUM(penalties_repaid_derived) - SUM(penalties_written_off_derived) - SUM(penalties_waived_derived)), 0) AS penalties_arrear,
			 COALESCE((SUM(fees) - SUM(fees_repaid_derived) - SUM(fees_written_off_derived) - SUM(fees_waived_derived)), 0) AS fees_arrear
			 FROM `tabLoan  Repayment Schedules` 
			where total_due > 0 
			and principal > 0
			and due_date < %(today)s
			GROUP BY loan
	 	),
	 	expect_schedule 
	 	AS (
			 SELECT COUNT(*) as expected_installments, loan, 
			 COALESCE((SUM(principal) + SUM(interest_due) + SUM(penalties) + SUM(fees)), 0) as total_expected FROM `tabLoan  Repayment Schedules` 
			 where due_date < %(today)s
			 GROUP BY loan
		),
	 	loan_outstanding 
	 	AS (
	 		SELECT COALESCE((SUM(principal) - SUM(principal_repaid_derived) - SUM(principal_written_off_derived)), 0) as principal_outstanding, loan 
	 		FROM `tabLoan  Repayment Schedules` GROUP BY loan
	 		),
	 	loans_list
	 	AS (
			SELECT loan.name as loan, arrears_schedule.days as installments, 
			arrears_schedule.principal_arrear as principal_arrear,
			arrears_schedule.interest_arrear as interest_arrear,
			employees.full_name as loan_officer, 
			clients.full_name as client_name, loan.creation as disbursement_date,
			loan.principal as principal, arrears_schedule.total_due as total_arrears, 
			expect_schedule.total_expected, loan_outstanding.principal_outstanding,
			loan.loan_type as loan_product, loan.status as status, loan.branch
			FROM `tabLoan Application Plus` as loan
			INNER JOIN  arrears_schedule on loan.name = arrears_schedule.loan
			INNER JOIN expect_schedule on loan.name = expect_schedule.loan
			INNER JOIN loan_outstanding on loan.name = loan_outstanding.loan
			LEFT JOIN tabEmployee employees ON loan.loan_portfolio = employees.name
			LEFT JOIN tabClient clients ON loan.clients = clients.name
	 	),
	 	loan_loss_provision 
	 	AS (
			SELECT parent, rate.`from` as range_from, rate.`to` as range_to, rate.loss_provision_percentage as percentage
			FROM `tabLoan Loss Provision Rate` as rate
	 	)
	 	
	 	SELECT loan.*, provisions.percentage as provision_percentage from loans_list as loan
	 	LEFT JOIN loan_loss_provision as provisions
	 	ON provisions.parent = loan.loan_product
	 		AND loan.installments between provisions.range_from and provisions.range_to
	 	WHERE loan.status = 'Active' 
		{conditions}
		
	""".format(conditions=conditions)

	data = frappe.db.sql(query, query_filters, as_dict=True)

	loan_portfolio = frappe.db.sql("""SELECT COALESCE(sum(principal_disbursed_derived), 0) as total
	FROM `tabLoan Application Plus`
	WHERE status = 'Active'
	""", as_dict=True)

	if len(loan_portfolio):
		loan_portfolio = loan_portfolio[0]["total"]

	if len(data):
		for row in data:
			arrears_rate = flt(row["total_arrears"]) / flt(row["total_expected"])

			arrears_rate = arrears_rate * 100

			row["arrears_rate"] = flt(arrears_rate, 2)

			portfolio_at_risk = flt(row["principal_outstanding"])/flt(loan_portfolio)

			portfolio_at_risk = portfolio_at_risk * 100

			row["portfolio_at_risk"] = flt(portfolio_at_risk, 2)

			loan_provision = (flt(row["provision_percentage"]) * flt(row["principal_outstanding"])) / 100

			row["loan_loss_provision"] = flt(loan_provision, 2)


	return data
