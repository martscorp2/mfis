# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe
from frappe.utils import getdate, flt

from frappe import _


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
        "maturity_date": filters.maturity_date,
        "status": filters.status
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
        # disbursments AS ( SELECT fund.fund_name, disburse.loan 
        # FROM `tabLoan Disbursement` as disburse
        # LEFT JOIN `tabLoan Fund` as fund on disburse.loan_fund = fund.name
        # )

        SELECT COUNT(schedules.name) as installments,
               loan.name AS loan,
               SUM(COALESCE(schedules.total_due, 0)) AS total_due,
               IFNULL(lt.last_payment_date, 'N/A') as last_payment_date,
               loans.creation AS disbursement_date,
               loan_products.product_name AS loan_product,
               loan.expected_maturity_date AS maturity_date,
               loan.principal as amount,
               SUM(schedules.principal) as principal_total,
               SUM(schedules.interest_due) as interest_total,
               SUM(schedules.penalties) as penalty_total,
               SUM(schedules.fees) as fees_total,
               schedules.name AS repayment_name,
               COALESCE((SUM(schedules.principal) - SUM(schedules.principal_repaid_derived) - SUM(schedules.principal_written_off_derived)), 0) AS principal_outstanding,
               COALESCE((SUM(schedules.interest_due) - SUM(schedules.interest_repaid_derived) - SUM(schedules.interest_written_off_derived) - SUM(schedules.interest_waived_derived)), 0) AS interest_outstanding,
               COALESCE((SUM(schedules.penalties) - SUM(schedules.penalties_repaid_derived) - SUM(schedules.penalties_written_off_derived) - SUM(schedules.penalties_waived_derived)), 0) AS penalties_outstanding,
               COALESCE((SUM(schedules.fees) - SUM(schedules.fees_repaid_derived) - SUM(schedules.fees_written_off_derived) - SUM(schedules.fees_waived_derived)), 0) AS fees_outstanding,
               IFNULL(employees.full_name, 'N/A') AS loan_officer,
               loan.branch AS branch,
               clients.full_name AS client_name,
               clients.mobile AS client_mobile
               # disbursments.fund_name as funds
        FROM `tabLoan  Repayment Schedules` AS schedules
        LEFT JOIN `tabLoan Application Plus` AS loan ON schedules.loan = loan.name
        LEFT JOIN tabEmployee employees ON loan.loan_portfolio = employees.name
        LEFT JOIN `tabLoan Product` loan_products ON loan.loan_product = loan_products.name
        LEFT JOIN tabClient clients ON loan.clients = clients.name
        LEFT JOIN LoanTransactions AS lt ON loan.name = lt.loan_name
        # LEFT JOIN disbursments on loan.name = disbursments.loan
        WHERE loan.status = %(status)s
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
            "fieldname": "client_mobile",
            "label": _("Mobile"),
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
        # {
        #     "fieldname": "funds",
        #     "label": _("Loan Fund"),
        #     "fieldtype": "Data",
        #     # "options": "Loan",
        #     "width": 120,
        # },
        {
            "fieldname": "loan_product",
            "label": _("Loan Product"),
            "fieldtype": "Data",
            # "options": "Loan",
            "width": 120,
        },
        {
            "fieldname": "disbursement_date",
            "label": _("Disbursement Date"),
            "fieldtype": "Date",
            "width": 120,
        },
        {
            "fieldname": "maturity_date",
            "label": _("Maturity Date"),
            "fieldtype": "Date",
            "width": 120,
        },
        {
            "fieldname": "principal_total",
            "label": _("Amount"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "interest_total",
            "label": _("Interest"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "fees_total",
            "label": _("Fees"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "penalty_total",
            "label": _("Penalties"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "amount",
            "label": _("Disbursed"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "principal_outstanding",
            "label": _("Principal Out.."),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "interest_outstanding",
            "label": _("Interest Out.."),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "fees_outstanding",
            "label": _("Fees Out.."),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "penalties_outstanding",
            "label": _("Penalties Out.."),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "total_outstanding",
            "label": _("Outstanding"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        # {
        #     "fieldname": "days_in_arrears",
        #     "label": _("Days in Arrears"),
        #     "fieldtype": "Int",
        #     "width": 200,
        # },
        {
            "fieldname": "currency",
            "label": _("Currency"),
            "fieldtype": "Link",
            "options": "Currency",
            "hidden": 1,
        },
    ]
