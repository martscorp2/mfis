# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
from frappe import _

import frappe


def execute(filters=None):
    columns = get_columns()

    data = get_data(filters)

    return columns, data


def get_columns():
    return [
        {
            "fieldname": "date",
            "label": _("Disbursement Date"),
            "fieldtype": "Date",
            "width": 120
        },
        {
            "fieldname": "branch",
            "label": _("Branch"),
            "fieldtype": "Data",
            # "options": "Branch",
            "width": 200,
        },
        {
            "fieldname": "last_day_of_repayment",
            "label": _("Last Day of Repayment"),
            "fieldtype": "Data",
            "width": 120
        },
        {
            "fieldname": "gender",
            "label": _("Gender"),
            "fieldtype": "Data",
            "width": 120
        },
        {
            "fieldname": "disbursed_amount",
            "label": _("Disbursed Amount"),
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
        {
            "fieldname": "guarantor_1",
            "label": "Guarantor (1st)",
            "fieldtype": "Data",
            "width": 120
        },
        {
            "fieldname": "guarantor_2",
            "label": "Guarantor (2nd)",
            "fieldtype": "Data",
            "width": 120
        },
        {
            "fieldname": "relationship_officer",
            "label": _("Relationship Officer"),
            "fieldtype": "Data",
            "width": 120,
        },
        {
            "fieldname": "loan_officer",
            "label": _("Credit Officer"),
            "fieldtype": "Data",
            "width": 120,
        },
        {
            "fieldname": "loan",
            "label": _("Loan Account"),
            "fieldtype": "Link",
            "options": "Loan",
            "width": 120,
        },
        {
            "fieldname": "client_name",
            "label": _("Loan Client"),
            "fieldtype": "Data",
            # "options": "Client",
            "width": 120,
        },
    ]


def get_data(filters=None):
    conditions = get_conditions(filters)

    query_filters = {
        "branch": filters.branch,
        "loan_officer": filters.loan_officer,
        "loan_fund": filters.loan_fund,
        "maturity_date": filters.maturity_date,
        "end_date": filters.end_date,
        "from_date": filters.from_date,
    }

    sql_query = """
    WITH last_transaction AS ( 
        SELECT MAX(repayment.created_on) as last_day_of_repayment, repayment.loan as loan 
        FROM `tabLoan Repayment` as repayment
        GROUP BY loan
     ),
     employee AS (
        SELECT full_name, name as employee_name
        FROM `tabEmployee`
     ),
     guarantors AS (
        SELECT 
            g.parent as loan,
            g.full_name as guarantor_full_name,
            ROW_NUMBER() OVER (PARTITION BY g.parent ORDER BY g.name) AS guarantor_rank
        FROM `tabGuarantors` as g
    )
    SELECT disbursement.disbursement_date as date,
    branch.branch_name as branch, IFNULL(last_trans.last_day_of_repayment, 'No Payments') as last_day_of_repayment,
    client.gender, disbursement.disbursed_amount,
    IFNULL(employee_acc.full_name, 'N/A') as relationship_officer,
    IFNULL(employee.full_name, 'N/A') as loan_officer,
    loan.name as loan, client.full_name as client_name, disbursement.loan_fund, 
    loan.expected_maturity_date,
    IFNULL(g1.guarantor_full_name, 'N/A') as guarantor_1,
    IFNULL(g2.guarantor_full_name, 'N/A') as guarantor_2
    FROM `tabLoan Application Plus` as loan
    JOIN `tabLoan Disbursement` as disbursement on disbursement.loan = loan.name
    LEFT JOIN last_transaction as last_trans on loan.name = last_trans.loan
    LEFT JOIN `tabBranch` as branch on loan.branch = branch.name
    LEFT JOIN `tabClient` as client on loan.clients = client.name
    LEFT JOIN `tabSavings Account` as account on loan.account_number = account.name
    LEFT JOIN employee on loan.loan_portfolio = employee.employee_name
    LEFT JOIN employee as employee_acc on account.staff_id = employee_acc.employee_name
    LEFT JOIN guarantors as g1 on loan.name = g1.loan AND g1.guarantor_rank = 1
    LEFT JOIN guarantors as g2 on loan.name = g2.loan AND g2.guarantor_rank = 2
    where loans.creation is not null
    {conditions}
    ORDER BY disbursement.disbursement_date desc
    """.format(conditions=conditions)

    data = frappe.db.sql(sql_query, query_filters, as_dict=True)

    if not data:
        return None

    return data


def get_conditions(filters):
    conditions = ""
    if filters.branch:
        conditions += " and loan.branch = %(branch)s"
    if filters.loan_officer:
        conditions += " and loan.loan_portfolio = %(loan_officer)s"
    if filters.loan_fund:
        conditions += " and disbursement.loan_fund = %(loan_fund)s"
    if filters.maturity_date:
        conditions += " and loan.expected_maturity_date = %(maturity_date)s"

    if filters.from_date and filters.end_date:
        conditions += "and disbursement.disbursement_date between %(from_date)s and %(end_date)s"

    return conditions
