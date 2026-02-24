import frappe

import mfis.accounts.accounting as accounting
import mfis
from frappe.utils import flt, cint
from mfis.accounts.general_ledger import make_gl_entries, make_reverse_gl_entries


def make_loan_gl_entry(doc, method):
    if cint(doc.flags.ignore_gl) == 1:
        return

    if cint(doc.is_import) == 1:
        return

    make_entries_loan(doc)

    # frappe.throw(f'{loan.is_import}')
    # if cint(loan.is_import) != 1:
    #     make_entries_loan(doc)


def make_entries_loan(doc):
    loan = frappe.get_doc('Loan', doc.loan)

    loan_product = loan.loan_product

    # saving_account_product = frappe.db.get_value("Savings Account", loan.client_account, 'saving_product')
    #
    # accounts = accounting.get_accounting_rule(transaction_type_of="Loan Transaction Type",
    #                                           loan_product=loan_product,
    #                                           transaction_type=doc.transaction_type,
    #                                           branch=doc.branch
    #                                           )

    branch = doc.branch
    company = doc.company
    cost_center = mfis.get_default_cost_center(branch=branch, company=company)
    gl_entries = []

    accounts = _clean_data(loan_product=loan_product, branch=branch, doc=doc)

    if accounts is not None:
        map_gl_entries(accounts, branch, cost_center, doc, gl_entries)

        if len(gl_entries) > 1:
            make_gl_entries(
                gl_entries,
                merge_entries=False,
            )


def map_gl_entries(accounts, branch, cost_center, doc, gl_entries):
    doc = frappe.get_doc("Loan Transaction", doc.name).as_dict(True)

    # frappe.throw(f"{flt(doc.principal_repaid_derived, 2)}")

    company = doc.get("company", None)

    if company is None:
        company = frappe.get_cached_value("Branch", doc.branch, "company") or None

        if company is None:
            frappe.log_error(f'GL error for {doc.name}', 'Missing company')

            return

    for account in accounts:
        account = frappe._dict(account)
        gl_entry = frappe._dict({
            "party_type": "Loan",
            "party": doc.loan,
            "voucher_type": "Loan Transaction",
            "voucher_no": doc.name,
            "cost_center": cost_center,
            "branch": branch,
            "account": account.account,
            "posting_date": frappe.utils.today(),
            "transaction_date": doc.created_on,
            "company": company
        })

        # frappe.throw(f'amount:{doc.amount} p:{doc.principal_repaid_derived} i:{doc.interest_repaid_derived}')

        if account.detail == "amount":
            set_credit_or_debit(account, doc.amount, gl_entry)

        if account.detail == "principal_repaid_derived":
            principal = doc.get('principal_repaid_derived', 0)
            if principal == 0:
                principal = doc.get('principal_recovered', 0)
            set_credit_or_debit(account, principal, gl_entry)

        if account.detail == "interest_repaid_derived":
            set_credit_or_debit(account, doc.interest_repaid_derived, gl_entry)

        if account.detail == "interest_recovered":
            set_credit_or_debit(account, doc.interest_recovered, gl_entry)

        if account.detail == "fees_repaid_derived":
            fees = doc.get('fees_repaid_derived', 0)
            if fees == 0:
                fees = doc.get('fees_recovered', 0)
            set_credit_or_debit(account, fees, gl_entry)

        if account.detail == "penalties_repaid_derived":
            penalties = doc.get('penalties_repaid_derived', 0)
            if penalties == 0:
                penalties = doc.get('penalties_recovered', 0)
            set_credit_or_debit(account, penalties, gl_entry)

        if float(gl_entry.get('credit', 0)) == 0 and float(gl_entry.get('debit', 0)) == 0:
            continue

        gl_entries.append(gl_entry)


def set_credit_or_debit(account, amount, gl_entry):
    if account.credit == 0:
        gl_entry.credit = amount
    if account.debit == 0:
        gl_entry.debit = amount


def get_account_rules(transaction_type=None):
    if transaction_type is None:
        return None

    rules = frappe.db.sql("""
    SELECT name 
    FROM `tabLoan Accounting Rule` as rules
    WHERE rules.transaction_type = %(transaction_type)s
    LIMIT 1
    """, {"transaction_type": transaction_type}, as_dict=True)

    if len(rules) == 0:
        return

    rule = rules[0]

    accounts = frappe.db.sql("""
    SELECT account.amount_type, account.entry_type, account.detail
    FROM `tabLoan Accounting Rule Account` as account 
    WHERE account.parent = %(rule)s
    """, {
        "rule": rule.name
    }, as_dict=True)

    if len(accounts) == 0:
        return

    return accounts


def get_loan_product_accounts(loan_product=None, branch=None):
    if loan_product is None or branch is None:
        return

    data = frappe.db.sql("""
            SELECT principal_outstanding, interest_outstanding, 
            income_from_interest, fees_outstanding, income_from_fees,
            penalties_outstanding, income_from_penalties, income_from_recovery, prd.loan_account
            FROM `tabLoan Product Accounts` as prd
            WHERE prd.parent = %(loan_product)s
            and prd.branch = %(branch)s
            LIMIT 1
            """, {
        "loan_product": loan_product,
        "branch": branch
    }, as_dict=True)

    if len(data) == 0:
        return

    loan_fund = frappe.db.get_value("Loan Product", loan_product, "fund")

    loan_fund_account = frappe.db.get_value("Loan Fund Account", {
        "branch": branch,
        "parent": loan_fund
    }, "gl_account")

    # frappe.throw(f'{loan_fund_account}')

    data = data[0]

    data["loan_fund"] = loan_fund_account
    data["amount"] = loan_fund_account

    return data


def _clean_data(loan_product, branch=None, doc=None):
    rules = get_account_rules(doc.transaction_type)

    if rules is None:
        return

    accounts = get_loan_product_accounts(loan_product, branch)

    if accounts is None:
        return

    outputs = []

    for rule in rules:
        rule = frappe._dict(rule)

        if rule.amount_type is None:
            continue

        account = accounts.get(rule["amount_type"])
        if rule.amount_type == "cash":
            user = frappe.session.user

            user_account = frappe.db.get_value("Employee", {
                "user": user
            }, "coa_account")

            if user_account:
                coa_account = user_account
            else:
                coa_account = frappe.db.get_value("Branch", doc.branch, "default_cash_account")

            # if doc.payment_method == "Savings Account":
            #     saving_product = frappe.db.get_value("Savings Account", doc.client_account, "saving_product")
            #     coa_account = frappe.db.get_value("Saving Product Accounts",
            #                                       {"branch": doc.branch,
            #                                        "parent": saving_product}, "portfolio_account")

            account = coa_account

        output = {"detail": rule.detail,
                  "credit": 0 if rule["entry_type"] == "credit" else None,
                  "debit": 0 if rule["entry_type"] != "credit" else None,
                  "account": account}

        outputs.append(output)

    # frappe.throw(f'{outputs}')

    return outputs
