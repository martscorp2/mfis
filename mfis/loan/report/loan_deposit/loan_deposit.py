# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

import frappe


def execute(filters=None):
    columns, data = [], []

    columns = get_columns()

    data = get_data(filters)

    return columns, data


def get_columns():
    return [
        {
            "fieldname": "trans_date",
            "fieldtype": "Date",
            "label": "Date",
            "width": 120
        },
        {
            "fieldname": "trans_id",
            "fieldtype": "Data",
            "label": "Transaction ID",
            "width": 100
        },
        {
            "fieldname": "trans_type",
            "fieldtype": "Data",
            "label": "Transaction Type",
            "width": 100,
        },
        {
            "fieldname": "loan",
            "fieldtype": "Data",
            "label": "Loan",
            "width": 120
        },
        {
            "fieldname": "amount",
            "fieldtype": "Currency",
            "label": "Amount",
            "width": 150
        },
        # {
        #     "fieldname": "relationship_officer",
        #     "fieldtype": "Data",
        #     "label": "Relationship Officer",
        #     "width": 150
        # },
        {
            "fieldname": "credit_officer",
            "fieldtype": "Data",
            "label": "Credit Officer",
            "width": 150
        }
    ]


def get_data(filters=None):
    conditions = ""

    if filters.branch:
        conditions += "where loan.branch = %(branch)s"

    if filters.loan:
        conditions += "and repayment.loan = %(loan)s"

    if filters.to_date and filters.from_date:
        conditions += " and repayment.created_on between %(from_date)s and %(to_date)s"

    if filters.loan_officer:
        conditions += " and loan.loan_portfolio = %(loan_officer)s"

    if filters.loan_product:
        conditions += " and loan.loan_product in %(loan.loan_product)"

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
    SELECT repayment.created_on as trans_date, 
    IFNULL(loan.loan_portfolio, 'N/A') as credit_officer,
    repayment.name  as trans_id,
    repayment.loan, 'Deposit' as trans_type,
    repayment.amount
    FROM `tabLoan Repayment` as repayment
    LEFT JOIN `tabLoan Application Plus` as loan on loan.name = repayment.loan
    {conditions}
    """.format(conditions=conditions)

    data = frappe.db.sql(sql_query, query_filters, as_dict=True)

    if not data:
        return None

    return data
