# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
from frappe import _
from frappe.utils import today, flt
import frappe


# import frappe


def execute(filters=None):
    columns, data = [], []

    columns = get_columns()

    data = get_data(filters)

    return columns, data

def get_data(filters):
    conditions = ""

    if filters.loan_officer:
        conditions += " and loan.loan_portfolio = %(loan_officer)s"

    if filters.branch:
        conditions += " and loan.branch = %(branch)s"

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
        WITH arrears_schedule AS ( 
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
         expect_schedule AS (
         SELECT loan, 
         COALESCE((SUM(principal) + SUM(interest_due) + SUM(penalties) + SUM(fees)), 0) as total_expected, 
         COALESCE((SUM(principal_repaid_derived) + SUM(interest_repaid_derived) + SUM(penalties_repaid_derived) + SUM(fees_repaid_derived)), 0) as total_paid 
         FROM `tabLoan  Repayment Schedules` 
         where due_date < %(today)s
         GROUP BY loan
         )
         
         SELECT loan.name as loan, arrears_schedule.days as installments, 
            arrears_schedule.principal_arrear as principal_arrear,
            arrears_schedule.interest_arrear as interest_arrear,
            employees.full_name as loan_officer, 
            clients.full_name as client_name, loans.creation as disbursement_date,
            expect_schedule.total_expected, expect_schedule.total_paid
            FROM `tabLoan Application Plus` as loan
            INNER JOIN  arrears_schedule on loan.name = arrears_schedule.loan
	        INNER JOIN expect_schedule on loan.name = expect_schedule.loan
            LEFT JOIN tabEmployee employees ON loan.loan_portfolio = employees.name
            LEFT JOIN tabClient clients ON loan.clients = clients.name
            LEFT JOIN `tabLoan Product` loan_products ON loan.loan_product = loan_products.name
            where loan.status = 'Active'
            {conditions}
         """.format(conditions=conditions)

    data = frappe.db.sql(query, query_filters, as_dict=True)

    if not data:
        return None

    if len(data):
        for row in data:
            recovery_rate = (flt(row["total_paid"]) / flt(row["total_expected"])) * 100

            row["recovery_rate"] = flt(recovery_rate, 2)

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
            "fieldname": "recovery_rate",
            "label": _("Recovery Rate"),
            "fieldtype": "float",
            "width": 150,
        },
        {
            "fieldname": "currency",
            "label": _("Currency"),
            "fieldtype": "Link",
            "options": "Currency",
            "hidden": 1,
        },
    ]
