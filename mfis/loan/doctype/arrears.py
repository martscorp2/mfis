import frappe
from frappe.utils import getdate, today, cint
from mfis import get_default_cost_center


def execute():
    for company in frappe.get_list("Company"):
        branches = frappe.get_list("Branch",
                                   filters={"company": company.name})

        for branch in branches:
            process_data(branch=branch.name, company=company.name)


def process_data(branch, company=None):
    products = frappe.get_list("Loan Product", fields=["name", "product_name"])

    for product in products:
        data = get_data(branch, product.name)
        make_jv(product=product, branch=branch, company=company, results=data)


def make_jv(product, branch, company, results):
    total = results[0].get("interest", 0)

    if total <= 0:
        return

    interest_outstanding_acc, income_from_interest_acc, interest_receivable = None, None, None
    try:
        interest_outstanding_acc, income_from_interest_acc, interest_receivable = frappe.db.get_value(
            "Loan Product Accounts",
            {"parent": product.name,
             "branch": branch
             }, ["interest_outstanding",
                 "income_from_interest",
                 "interest_receivable"])

    except Exception as e:
        frappe.log_error("Accounts not found", f"Branch: {branch} product: {product.product_name} \n {str(e)}")

    if interest_outstanding_acc is None or income_from_interest_acc is None:
        return
    cost_center = frappe.get_cached_value("Branch", branch, "cost_center")

    journal_entry = frappe.new_doc("Journal Entry")
    journal_entry.title = f"Arrears posting {product.product_name} {branch}"
    journal_entry.voucher_type = "Journal Entry"
    journal_entry.branch = branch
    journal_entry.company = company
    journal_entry.posting_date = today()

    # receivable
    journal_entry.append("accounts", {
        "account": interest_outstanding_acc,
        "debit": total,
        "debit_in_account_currency": total,
        "against_account": income_from_interest_acc,
        "cost_center": cost_center
    })

    # income
    journal_entry.append("accounts", {
        "account": income_from_interest_acc,
        "credit": total,
        "credit_in_account_currency": total,
        "against_account": interest_outstanding_acc,
        "cost_center": cost_center
    })

    journal_entry.insert(ignore_permissions=True)
    journal_entry.flags.ignore_permissions = True
    journal_entry.submit()


def get_data(branch=None, product=None):
    date = today()

    sub_query_1 = """
        SELECT loan,
        COALESCE((SUM(repayments.interest_due) - SUM(repayments.interest_repaid_derived) - SUM(repayments.interest_written_off_derived) - SUM(repayments.interest_waived_derived)), 0) AS interest
        FROM `tabLoan  Repayment Schedules` repayments
        WHERE repayments.due_date < %(today)s
        AND repayments.total_due > 0
        GROUP BY repayments.loan
        """

    query = """
    SELECT * 
    FROM {arrears} as arrears
    LEFT JOIN `tabLoan Application Plus` as loans on loans.name = arrears.loan
    where loans.loan_product = %(product)s
    GROUP BY loans.loan_product
    """.format(arrears=sub_query_1)

    data = frappe.db.sql(query, {"today": date, "branch": branch, "product": product}, as_dict=True)

    if not len(data):
        return None

    return data

def get_loans_with_arrears():
    date = today()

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
    SELECT sub_query_1.*, loans.loan_product, 
    transactions.last_payment_date, loans.disbursed_on AS disbursement_date,
    loan_products.product_name AS loan_product, loans.expected_maturity_date AS maturity_date,
    loans.principal, employees.full_name AS loan_officer, loans.branch AS branch,
    clients.full_name AS client_name, clients.mobile AS client_mobile
    FROM ({sub_query_1}) as sub_query_1
    LEFT JOIN `tabLoan Application Plus` as loans on loans.name = sub_query_1.loan
    LEFT JOIN ({last_transaction}) as transactions on transactions.loan = loans.name
    LEFT JOIN tabClient clients ON loans.client = clients.name
    LEFT JOIN tabEmployee employees ON loans.credit_officer = employees.name 
        LEFT JOIN `tabLoan Product` loan_products ON loans.loan_product = loan_products.name
    WHERE loans.status = 'Running'
    and transactions.last_payment_date IS NOT NULL
    ORDER BY sub_query_1.installments DESC
    """.format(sub_query_1=sub_query_1, last_transaction=last_transaction)

    data = frappe.db.sql(query, {"today": date}, as_dict=True)

    return data
