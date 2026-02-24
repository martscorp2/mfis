# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
from datetime import datetime

import frappe

from frappe import _
from frappe.utils import getdate, today, flt
from frappe.query_builder.functions import Count, GROUP_CONCAT, Sum

import dateutil.parser as parser


def execute(filters=None):
    columns, data = [], []

    columns = get_columns()

    data = get_data(filters)

    return columns, data


def get_columns():
    return [
        {
            "fieldname": "disbursement_date",
            "label": _("Disbursement Date"),
            "fieldtype": "Date",
            "width": 120,
        },
        {
            "fieldname": "last_payment_date",
            "label": _("Last Day of Repayment"),
            "fieldtype": "Data",
            "width": 200,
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
            "width": 200,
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
            "fieldname": "amount",
            "label": _("Amount Disbursed"),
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
            "fieldname": "penalty_paid",
            "label": _("Penalties Paid"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "principal_outstanding",
            "label": _("Principal Outstanding"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "interest_outstanding",
            "label": _("Interest Outstanding"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "penalties_outstanding",
            "label": _("Penalties Outstanding"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "total_outstanding",
            "label": _("Total Outstanding"),
            "fieldtype": "Currency",
            "options": "currency",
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


def get_data(filters):
    conditions = ""

    if filters.loan_officer:
        conditions += " and loan.loan_portfolio = %(loan_officer)s"

    if filters.branch:
        conditions += " and loan.branch = %(branch)s"

    if filters.loan:
        conditions += " and loan.name = %(loan)s"

    if filters.loan_product:
        conditions += " and loan.loan_product in %(loan_product)s"

    if filters.to_date and filters.from_date:
        conditions += " and loans.creation between %(from_date)s and %(to_date)s"

    if filters.maturity_date:
        conditions += " and loan.expected_maturity_date = %(maturity_date)s"

    query_filters = {
        "branch": filters.branch,
        "from_date": filters.from_date,
        "to_date": filters.to_date,
        "loan_officer": filters.loan_officer,
        "loan_product": filters.loan_product,
        "loan": filters.loan,
        "maturity_date": filters.maturity_date
    }

    sql_query = """
        WITH LoanTransactions AS (
        SELECT loan.name AS loan_name,
               MAX(transactions.created_on) AS last_payment_date
        FROM `tabLoan Transaction2` AS transactions
        LEFT JOIN `tabLoan Application Plus` AS loan ON transactions.loan = loan.name
        WHERE transactions.credit > 0
        GROUP BY loan_name
        )

        SELECT COUNT(schedules.name) as installments,
               loan.name AS loan,
               SUM(COALESCE(schedules.total_due, 0)) AS total_due,
               IFNULL(lt.last_payment_date, 'N/A') as last_payment_date,
               loans.creation AS disbursement_date,
               loan_products.product_name AS loan_product,
               loan.expected_maturity_date AS maturity_date,
               loan.principal as amount,
               SUM(schedules.principal_repaid_derived) as principal_paid,
               SUM(schedules.interest_repaid_derived) as interest_paid,
               SUM(schedules.penalties_repaid_derived) as penalty_paid,
               schedules.name AS repayment_name,
               COALESCE((SUM(schedules.principal) - SUM(schedules.principal_repaid_derived) - SUM(schedules.principal_written_off_derived)), 0) AS principal_outstanding,
               COALESCE((SUM(schedules.interest_due) - SUM(schedules.interest_repaid_derived) - SUM(schedules.interest_written_off_derived) - SUM(schedules.interest_waived_derived)), 0) AS interest_outstanding,
               COALESCE((SUM(schedules.penalties) - SUM(schedules.penalties_repaid_derived) - SUM(schedules.penalties_written_off_derived) - SUM(schedules.penalties_waived_derived)), 0) AS penalties_outstanding,
               COALESCE((SUM(schedules.fees) - SUM(schedules.fees_repaid_derived) - SUM(schedules.fees_written_off_derived) - SUM(schedules.fees_waived_derived)), 0) AS fees_outstanding,
               IFNULL(employees.full_name, 'N/A') AS loan_officer,
               loan.branch AS branch,
               clients.full_name AS client_name,
               clients.mobile AS client_mobile
        FROM `tabLoan  Repayment Schedules` AS schedules
        LEFT JOIN `tabLoan Application Plus` AS loan ON schedules.loan = loan.name
        LEFT JOIN tabEmployee employees ON loan.loan_portfolio = employees.name
        LEFT JOIN `tabLoan Product` loan_products ON loan.loan_product = loan_products.name
        LEFT JOIN tabClient clients ON loan.clients = clients.name
        LEFT JOIN LoanTransactions AS lt ON loan.name = lt.loan_name
        WHERE loan.status = 'Active'
        {conditions}
        GROUP BY loan.name, loans.creation
        ORDER BY loans.creation;
    """.format(conditions=conditions)

    data = frappe.db.sql(sql_query, query_filters, as_dict=True)

    if len(data):
        for row in data:
            if row["loan"] is None:
                continue

            total_outstanding = row["principal_outstanding"] + row["interest_outstanding"] + row["penalties_outstanding"] + row["fees_outstanding"]

            row["total_outstanding"] = flt(total_outstanding, 2)


    if not data:
        return None

    print(data[0])

    return data
