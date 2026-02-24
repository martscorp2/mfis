# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
from datetime import datetime

import frappe

from frappe import _
from frappe.utils import getdate, today, now
from frappe.query_builder.functions import Count, GROUP_CONCAT, Sum

import dateutil.parser as parser


def execute(filters=None):
    columns, data = [], []

    columns = get_columns()

    data = get_data(filters)

    return columns, data


def get_datas(filters):
    conditions = ""

    if filters.loan_officer:
        conditions += " and loans.loan_portfolio = %(loan_officer)s"

    if filters.loan:
        conditions += " and loans.name = %(loan)s"

    if filters.loan_product:
        conditions += " and loans.loan_type = %(loan_product)s"

    query_filters = {
        "branch": filters.branch,
        "loan_officer": filters.loan_officer,
        "loan_product": filters.loan_product,
        "end_date": filters.end_date,
        "loan": filters.loan,
    }

    data = frappe.db.sql(
        """
        SELECT employees.full_name as loan_officer, loans.branch as branch, clients.full_name as client_name,
        clients.mobile as client_mobile, loans.name as loan, loan_products.product_name as loan_product,
        loans.disbursed_on as disbursement_date, loans.expected_maturity_date as maturity_date,
        (SELECT MAX(created_on) FROM `tabLoan Transaction2` transactions WHERE loan=loans.name ) as last_payment_date,
        loans.principal, repayments.name as repayment_name,
        coalesce(sum(repayments.principal - repayments.principal_repaid_derived - repayments.principal_written_off_derived), 0) as principal_arrear, 
        coalesce(sum(repayments.interest_due - repayments.interest_repaid_derived - repayments.interest_written_off_derived - repayments.interest_waived_derived), 0) as interest_arrear, 
        coalesce(sum(repayments.fees - repayments.fees_repaid_derived - repayments.fees_written_off_derived - repayments.fees_waived_derived), 0) as fees_arrear, 
        coalesce(sum(repayments.penalties - repayments.penalties_repaid_derived - repayments.penalties_written_off_derived - repayments.penalties_waived_derived), 0) as penalties_arrear	 
        FROM `tabLoan Application Plus` as loans
        LEFT JOIN `tabLoan  Repayment Schedules` repayments on loans.name = repayments.loan
        LEFT JOIN `tabLoan Product` loan_products on loans.loan_type = loan_products.name
        LEFT JOIN tabEmployee employees on loans.loan_portfolio = employees.name
        JOIN tabClient clients on loans.client = clients.name
        WHERE 
            repayments.due_date < %(end_date)s 
            and total_due > 0
            and loans.status = 'Running'
            {conditions}
        """.format(conditions=conditions),
        query_filters,
        as_dict=True
    )

    totals = {
        "principal": 0,
        "interest": 0,
        "fees": 0,
        "penalties": 0,
        "total": 0
    }

    if not data:
        return None

    cleaned_data = []

    if len(data) > 0:

        for trans in data:
            row = trans

            overdues = frappe.db.sql(
                """
                SELECT due_date
                FROM `tabLoan  Repayment Schedules`
                where loan = %(loan)s
                and due_date < %(end_date)s
                and total_due  > 0  
                ORDER BY due_date DESC
                LIMIT 1
                """, {
                    "loan": row["loan"],
                    "end_date": filters.end_date
                },
                as_dict=True
            )

            row["total_overdue"] = 0
            row["total_overdue"] = row["principal_arrear"] + row["interest_arrear"] + row["fees_arrear"] + row[
                "penalties_arrear"]

            if row["total_overdue"] > 0:
                row["days_since_last_payment"] = frappe.utils.date_diff(getdate(filters.end_date),
                                                                        getdate(row["last_payment_date"]))

                row["days_in_arrears"] = frappe.utils.date_diff(getdate(overdues[0]["due_date"]), getdate())

            else:
                row["days_since_last_payment"] = 0
                row["days_in_arrears"] = 0

            if row["maturity_date"] is not None:
                row["remaining_days"] = frappe.utils.date_diff(getdate(row["maturity_date"]), getdate())

            else:
                row["remaining_days"] = None

            cleaned_data.append(row)

    return cleaned_data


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
            "options": "Loan",
            "width": 120,
        },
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
        # {
        #     "fieldname": "remaining_days",
        #     "label": _("Remaining Days"),
        #     "fieldtype": "Int",
        #     "width": 120,
        # },
        {
            "fieldname": "principal",
            "label": _("Amount"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "principal_arrear",
            "label": _("Principal"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "interest_arrear",
            "label": _("Interest"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "fees_arrear",
            "label": _("Fees"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "penalties_arrear",
            "label": _("Penalties"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "total_due",
            "label": _("Total"),
            "fieldtype": "Currency",
            "options": "currency",
            "width": 120,
        },
        {
            "fieldname": "installments",
            "label": _("Installments in Arrears"),
            "fieldtype": "Int",
            "width": 200,
        },
        {
            "fieldname": "last_payment_date",
            "label": _("Last Payment Date"),
            "fieldtype": "Data",
            "width": 200,
        },
        {
            "fieldname": "days_since_last_payment",
            "label": _("Days since last Payment"),
            "fieldtype": "Data",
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


def get_data(filters):
    conditions = ""

    if filters.loan_officer:
        conditions += " and loans.loan_portfolio = %(loan_officer)s"

    if filters.branch:
        conditions += " and loans.branch = %(branch)s"

    if filters.loan:
        conditions += " and loans.name = %(loan)s"

    if filters.loan_product:
        conditions += " and loans.loan_type = %(loan_product)s"

    query_filters = {
        "branch": filters.branch,
        "loan_officer": filters.loan_officer,
        "loan_product": filters.loan_product,
        "end_date": filters.end_date,
        "loan": filters.loan,
        "today": today()
    }
    # sql_query = """
    #     WITH LoanTransactions AS (
    #     SELECT loan.name AS loan_name,
    #            MAX(transactions.created_on) AS last_payment_date
    #     FROM `tabLoan Transaction2` AS transactions
    #     LEFT JOIN tabLoan AS loan ON transactions.loan = loan.name
    #     WHERE transactions.credit > 0
    #     GROUP BY loan_name
    #     )
    #
    #     SELECT COUNT(schedules.name) as installments,
    #            loan.name AS loan,
    #            SUM(COALESCE(schedules.total_due, 0)) AS total_due,
    #            lt.last_payment_date,
    #            loans.creation AS disbursement_date,
    #            loan_products.product_name AS loan_product,
    #            loan.expected_maturity_date AS maturity_date,
    #            loan.principal,
    #            schedules.name AS repayment_name,
    #            COALESCE((SUM(schedules.principal) - SUM(schedules.principal_repaid_derived) - SUM(schedules.principal_written_off_derived)), 0) AS principal_arrear,
    #            COALESCE((SUM(schedules.interest_due) - SUM(schedules.interest_repaid_derived) - SUM(schedules.interest_written_off_derived) - SUM(schedules.interest_waived_derived)), 0) AS interest_arrear,
    #            COALESCE((SUM(schedules.penalties) - SUM(schedules.penalties_repaid_derived) - SUM(schedules.penalties_written_off_derived) - SUM(schedules.penalties_waived_derived)), 0) AS penalties_arrear,
    #            COALESCE((SUM(schedules.fees) - SUM(schedules.fees_repaid_derived) - SUM(schedules.fees_written_off_derived) - SUM(schedules.fees_waived_derived)), 0) AS fees_arrear,
    #            employees.full_name AS loan_officer,
    #            loan.branch AS branch,
    #            clients.full_name AS client_name,
    #            clients.mobile AS client_mobile
    #     FROM `tabLoan  Repayment Schedules` AS schedules
    #     LEFT JOIN tabLoan AS loan ON schedules.loan = loan.name
    #     LEFT JOIN tabEmployee employees ON loan.loan_portfolio = employees.name
    #     LEFT JOIN `tabLoan Product` loan_products ON loan.loan_product = loan_products.name
    #     LEFT JOIN tabClient clients ON loan.clients = clients.name
    #     LEFT JOIN LoanTransactions AS lt ON loan.name = lt.loan_name
    #     WHERE schedules.total_due > 0
    #     AND schedules.due_date < %(today)s
    #     and loan.status = 'Active'
    #     {conditions}
    #     GROUP BY loan.name
    #     ORDER BY loans.creation;
    # """.format(conditions=conditions)
    sub_query_1 = """
        SELECT SUM(COALESCE(repayments.total_due)) as total_due, loan, count(repayments.name) as installments,
        COALESCE((SUM(repayments.principal) - SUM(repayments.principal_repaid_derived) - SUM(repayments.principal_written_off_derived)), 0) AS principal_arrear,
       COALESCE((SUM(repayments.interest_due) - SUM(repayments.interest_repaid_derived) - SUM(repayments.interest_written_off_derived) - SUM(repayments.interest_waived_derived)), 0) AS interest_arrear,
       COALESCE((SUM(repayments.penalties) - SUM(repayments.penalties_repaid_derived) - SUM(repayments.penalties_written_off_derived) - SUM(repayments.penalties_waived_derived)), 0) AS penalties_arrear,
       COALESCE((SUM(repayments.fees) - SUM(repayments.fees_repaid_derived) - SUM(repayments.fees_written_off_derived) - SUM(repayments.fees_waived_derived)), 0) AS fees_arrear
        FROM `tabLoan  Repayment Schedules` repayments
        WHERE repayments.due_date < %(today)s
        AND repayments.total_due > 0
        GROUP BY repayments.loan
        """

    last_transaction = """
        SELECT transactions.loan, MAX(transactions.created_on) as last_payment_date
        FROM `tabLoan Transaction2` AS transactions
        WHERE transactions.credit > 0
        GROUP BY transactions.loan
        """

    query = """
        SELECT sub_query_1.*, loans.loan_type, 
        transactions.last_payment_date, loans.creation AS disbursement_date,
        loan_products.product_name AS loan_product, loans.expected_maturity_date AS maturity_date,
        loans.principal, employees.full_name AS loan_officer, loans.branch AS branch,
        clients.full_name AS client_name, clients.mobile AS client_mobile
        FROM ({sub_query_1}) as sub_query_1
        LEFT JOIN `tabLoan Application Plus` as loans on loans.name = sub_query_1.loan
        LEFT JOIN ({last_transaction}) as transactions on transactions.loan = loans.name
        LEFT JOIN tabClient clients ON loans.clients = clients.name
        LEFT JOIN tabEmployee employees ON loans.loan_portfolio = employees.name 
            LEFT JOIN `tabLoan Product` loan_products ON loans.loan_type = loan_products.name
        WHERE loans.status = 'Active'
        {conditions}
        ORDER BY sub_query_1.installments DESC
        """.format(sub_query_1=sub_query_1, last_transaction=last_transaction, conditions=conditions)

    data = frappe.db.sql(query, query_filters, as_dict=True)

    if len(data):
        for row in data:
            if row["loan"] is None:
                continue

            if row["last_payment_date"] is None:
                days_since = "No payments"
                row["last_payment_date"] = 'N/A'
            else:
                last_date = parser.parse(str(row["last_payment_date"]))

                format_string = '%Y-%m-%dT%H:%M:%S'

                parsed_date = datetime.strptime(last_date.isoformat(), format_string)

                # row["last_payment_date"] = parsed_date

                days_since = frappe.utils.pretty_date(frappe.utils.add_to_date(parsed_date, days=1))

                # days_since = frappe.utils.date_diff(now(), getdate(row["last_payment_date"]))

            row["days_since_last_payment"] = days_since

    if not data:
        return None

    return data

