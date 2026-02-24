# Copyright (c) 2024, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import today, flt


def execute(filters=None):
    columns = get_columns()

    data = get_data(filters)

    return columns, data


def get_data(filters):
    data = []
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

    sql_query = """
        SELECT 
            parameter,
            SUM(amount) AS amount,
            COUNT(DISTINCT loan_name) AS nos
        FROM (
            SELECT 
                'Loans Disbursed' AS parameter,
                disbursed_amount AS amount,
                loan.name AS loan_name
            FROM 
                `tabLoan Disbursement` AS disbursment
                LEFT JOIN `tabLoan Application Plus` AS loan ON loan.name = disbursment.loan
            WHERE 
                loan.status = 'Active'
                AND disbursment.docstatus = 1
                {conditions}
        
            UNION ALL
        
            SELECT 
                'Principal Outstanding' AS parameter,
                # (schedule.principal - schedule.principal_repaid_derived - schedule.principal_written_off_derived) AS amount,
                loan.principal_outstanding_derived as amount,
                loan.name AS loan_name
            FROM 
                tabLoan AS loan
                # `tabLoan  Repayment Schedules` AS schedule
                # LEFT JOIN tabLoan AS loan ON loan.name = schedule.loan
            WHERE 
                loan.status = 'Active'
                # AND schedule.total_due > 0
                {conditions}
        
            UNION ALL
        
            SELECT
                'Non Performing Loans (360 Days Above)' AS parameter,
                loan.principal_outstanding_derived AS amount,
                loan.name AS loan_name
            FROM 
                tabLoan AS loan
                JOIN `tabLoan Repayment` AS repayment ON repayment.loan = loan.name
            WHERE
                loan.status = 'Active'
                AND DATEDIFF(CURDATE(), repayment.created_on) BETWEEN 180 AND 360
                {conditions}
            GROUP BY loan.name
            
            UNION ALL
            
            SELECT
                'Non Performing Loans (180 Days Above)' AS parameter,
                loan.principal_outstanding_derived AS amount,
                loan.name AS loan_name
            FROM 
                tabLoan AS loan
                LEFT JOIN `tabLoan Repayment` AS repayment ON repayment.loan = loan.name
            WHERE
                loan.status = 'Active'
                AND DATEDIFF(CURDATE(), repayment.created_on) BETWEEN 0 AND 180
                {conditions}
            GROUP BY loan.name
            
        ) AS combined_data
        GROUP BY parameter;
          
    """.format(conditions=conditions)

    results = frappe.db.sql(sql_query, query_filters, as_dict=True)

    if results:
        data = results


    return data


def get_principal_outstanding(conditions, data):
    sql_query = """
    SELECT SUM(schedule.principal - schedule.principal_repaid_derived - schedule.principal_written_off_derived) as principal_outstanding,
    COUNT(DISTINCT loan.name) as outstanding_count
    FROM `tabLoan  Repayment Schedules` as schedule
    LEFT JOIN tabLoan as loan on loan.name = schedule.loan
    and schedule.total_due > 0
    WHERE loan.status = 'Active'
    {conditions}
    """.format(conditions=conditions)
    results = frappe.db.sql(sql_query, as_dict=True)
    if results:
        results = results[0]
        data.append({
            "parameter": "Principle Outstanding",
            "no": results.get('outstanding_count', 0),
            "value": results.get('principal_outstanding', 0)
        })


def get_disbursements(conditions, data):
    sql_query = """
    SELECT SUM(disbursment.disbursed_amount) as total_disbursed,
    COUNT(disbursment.name) as disbursement_count
    FROM `tabLoan Disbursement` as disbursment
    LEFT  JOIN tabLoan as loan on loan.name = disbursment.loan
    where loan.status = 'Active'
    and disbursment.docstatus = 1
    {conditions}
    # GROUP BY loan.name
    """.format(conditions=conditions)
    results = frappe.db.sql(sql_query, as_dict=True)
    if results:
        results = results[0]
        data.append({
            "parameter": "Loans Disbursed",
            "no": results.get('disbursement_count', 0),
            "value": results.get('total_disbursed')
        })


def get_columns():
    return [
        {
            "fieldname": "parameter",
            "label": _("Parameter"),
            "fieldtype": "Data",
            "width": 300
        },
        {
            "fieldname": "nos",
            "label": _("Nos"),
            "fieldtype": "Int",
            "width": 120
        },
        {
            "fieldname": "amount",
            "label": _("Value"),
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
