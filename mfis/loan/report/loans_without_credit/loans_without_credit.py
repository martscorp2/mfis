# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

import frappe


def execute(filters=None):
    columns = get_columns()

    data = get_data(filters)

    return columns, data


def get_data(filters=None):
    conditions = ""

    query_filters = {
        "branch": filters.branch
    }

    data = frappe.db.sql("""
	SELECT transactions.loan as loan_ref,
	MAX(transactions.created_on) AS last_credit_date,
	DATEDIFF(CURDATE(), MAX(transactions.created_on)) AS days
	FROM `tabLoan Transaction2` as transactions
	where transactions.credit > 0
	and transactions.branch = %(branch)s
	GROUP BY transactions.loan
	""", query_filters, as_dict=True)

    if not data:
        return None

    return data


def get_columns():
    return [
        {
            "fieldname": "loan_ref",
            "label": "Loan",
            "fieldtype": "Link",
            "options": "Loan",
            "width": 150,
        },
        {
            "fieldname": "last_credit_date",
            "label": "Last Date",
            "fieldtype": "Date",
            "width": 120,
        },
        {
            "fieldname": "days",
            "label": "Days",
            "fieldtype": "Int",
            "width": 100,
        },

    ]
