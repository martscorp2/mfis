import frappe

import mfis.accounts.accounting as accounting
import mfis
from frappe.utils import flt, cint
from frappe.utils.background_jobs import enqueue
from mfis.accounts.general_ledger import make_gl_entries, make_reverse_gl_entries


def make_savings_gl_entry(doc, method):
    if not frappe.local.flags.ignore_gl_entry or doc.is_import == 0:
        if doc.is_inter_branch == 0:
            enqueue(
                method=make_entries_savings(doc, doc.branch),
                queue="long",
                timeout=300,
                event=None,
                job_name=None,
                is_async=True,
                now=False
            )
            # make_entries_savings(doc, doc.branch)

        if doc.is_inter_branch == 1:
            enqueue(
                method=make_entries_savings(doc, doc.account_branch, inter_branch=True),
                queue="long",
                timeout=300,
                event=None,
                job_name=None,
                is_async=True,
                now=False
            )
            # make_entries_savings(doc, doc.account_branch, inter_branch=True)


def make_entries_savings(doc, branch, inter_branch=False):
    saving_account_product = frappe.db.get_value("Savings Account", doc.account, 'saving_product')

    doc_inter_branch_status = doc.is_inter_branch

    accounts = get_mapping(doc, saving_account_product, inter_branch=inter_branch)

    cost_center = mfis.get_default_cost_center(branch)
    gl_entries = []

    if accounts is not None:
        map_gl_entries(accounts, branch, cost_center, doc, gl_entries)

        if len(gl_entries) > 1:
            make_gl_entries(
                gl_entries,
                merge_entries=False,
            )


def map_gl_entries(accounts, branch, cost_center, doc, gl_entries):
    doc = frappe.get_doc("Saving Transaction", doc.name)

    doc.get_latest()

    overdraft = doc.overdraft or 0
    overdraft_recovered = doc.overdraft_recovered or 0

    company = doc.get("company", None)

    if company is None:
        company = frappe.get_cached_value("Branch", doc.get("branch"), "company") or None

        if company is None:
            frappe.log_error(f'GL error for {doc.name}', 'Missing company')

            return

    for account in accounts:
        account = frappe._dict(account)

        if account.amount == 0:
            continue

        gl_entry = frappe._dict({
            "party_type": "Savings Account",
            "party": doc.account,
            "voucher_type": "Saving Transaction",
            "voucher_no": doc.name,
            "cost_center": account.cost_center,
            "branch": account.branch,
            "account": account.account,
            "posting_date": frappe.utils.today(),
            "transaction_date": doc.posting_date,
            "credit": account.credit,
            "debit": account.debit,
            "company": company
        })

        gl_entries.append(gl_entry)


def get_mapping(doc, saving_product, inter_branch=False):
    account_mappings = get_account_mapping(doc, saving_product)

    # frappe.throw(f'{account_mappings}')

    if len(account_mappings) == 0:
        return

    account_mappings = account_mappings[0]

    overdraft = doc.overdraft or doc.flags._overdraw or 0

    if doc.charge is not None:
        product = saving_product
        parent_type = 'Saving Product'

        income_accounts = frappe.db.sql("""
                            SELECT income_account, accounts_receivable, branch, account.charge as charge
                            FROM `tabSaving Product Charge` as account
                            LEFT join `tabSavings Charges` as charges on account.charge = charges.name
                            WHERE account.branch = %(branch)s
                            and parenttype = %(parent_type)s
                            and parent = %(product)s
                            and account.charge = %(charge)s
                            and account.active = 1
                            LIMIT 1
                            """, {
            "branch": doc.branch,
            "product": product,
            "charge": doc.charge,
            "parent_type": parent_type
        }, as_dict=True)

        if doc.loan is not None or doc.loan_application is not None:
            parent_type = 'Loan Charge'

            if doc.loan:
                product = frappe.db.get_value("Loan", doc.loan, 'loan_product')

            if doc.loan_application:
                product = frappe.db.get_value("Loan Application", doc.loan_application, 'loan_product')

            income_accounts = frappe.db.sql("""
                                SELECT account.income_account, account.accounts_receivable, account.branch, account.charge as charge
                                FROM `tabLoan Product Charge` as account
                                LEFT join `tabLoan Charge` as charges on account.charge = charges.name
                                WHERE account.branch = %(branch)s
                                and account.parenttype = 'Loan Product'
                                and account.parent = %(product)s
                                and account.charge = %(charge)s
                                and account.active = 1
                                LIMIT 1
                                """, {
                "branch": doc.branch,
                "product": product,
                "charge": doc.charge,
                "parent_type": parent_type
            }, as_dict=True)

            # frappe.throw(f'{income_accounts}')

        if len(income_accounts) == 0:
            return

        income_accounts = income_accounts[0]
        account_mappings['income_account'] = income_accounts['income_account']
        if overdraft > 0:
            account_mappings['accounts_receivable'] = income_accounts['accounts_receivable']

    account_mappings_acc = None

    if inter_branch is True:
        account_mappings_acc = frappe.db.sql("""
                    SELECT portfolio_account, inter_branch_account, overdraw_account, branch
                    FROM `tabSaving Product Accounts` as account
                    WHERE branch = %(acc_branch)s
                    and account.parent = %(saving_product)s
                    LIMIT 1
                    """, {
            "acc_branch": doc.account_branch,
            "saving_product": saving_product
        }, as_dict=True)

        if len(account_mappings_acc) == 0:
            return

        account_mappings_acc = account_mappings_acc[0]

        account_mappings["portfolio_account"] = account_mappings_acc["portfolio_account"]

        account_mappings["overdraw_account"] = account_mappings_acc["overdraw_account"]

    if account_mappings:
        user = frappe.session.user
        user_account = frappe.db.get_value("Employee", {
            "user": user
        }, "coa_account")

        if user_account:
            coa_account = user_account
        else:
            coa_account = frappe.db.get_value("Branch", doc.branch, "default_cash_account")

        if doc.loan and doc.transaction_type_name == "Deposit":

            fund = frappe.db.get_value("Loan", doc.loan, 'loan_fund')

            fund_account = frappe.db.get_value("Loan Fund Account", {
                "branch": doc.branch,
                "parent": fund
            }, "gl_account")

            if fund_account is None:
                frappe.throw("Please add loan fund GL account")

            coa_account = fund_account

        account_mappings["cash"] = coa_account

        if account_mappings["cash"] is None or account_mappings["cash"] == "":
            frappe.throw(f"Please add default cash account")

    rule_list = frappe.db.sql("""
    SELECT account.detail, account.entry_type, account.account, account.branch
    FROM `tabSaving Accounting Rule` as rule
    JOIN `tabSaving Accounting Rule Account` as account on rule.name = account.parent
    WHERE rule.transaction_type = %(transaction_type)s
    """, {"transaction_type": doc.transaction_type}, as_dict=True)

    if len(rule_list) == 0:
        return

    total_amount = doc.amount
    detail_values = {
        "Total": total_amount
    }

    if inter_branch is True:
        detail_values["Inter-branch"] = total_amount
    overdraft_recovered = doc.overdraft_recovered or doc.flags.overdraft_recovered or 0

    if overdraft > 0:
        total_amount = flt(total_amount) - flt(abs(overdraft))
        detail_values["Total"] = total_amount
        detail_values["Overdraft"] = overdraft

    if overdraft_recovered > 0:
        total_amount = flt(total_amount) - flt(abs(overdraft_recovered))
        detail_values["Total"] = total_amount
        detail_values["Overdraft Recovery"] = overdraft_recovered

    # Mapping the account names to their codes and updating the detail values
    for index, rule in enumerate(rule_list):
        account_name = rule['account']

        if account_name == "interest_expense_account":
            interest_expense_account = frappe.db.get_value("Interest Accounts", {
                "branch": doc.branch
            }, "interest_expense_account")

            rule['account'] = interest_expense_account

        if account_name == "provision_for_interests_account":
            provision_for_interests_account = frappe.db.get_value("Interest Accounts", {
                "branch": doc.branch
            }, "provision_for_interests_account")

            rule['account'] = provision_for_interests_account

        if account_name in account_mappings:
            rule['account'] = account_mappings[account_name]
        detail = rule['detail']
        if detail in detail_values:
            rule['amount'] = detail_values[detail]
        else:
            rule['amount'] = 0

        if inter_branch is True:
            if rule['branch'] == "Account" and rule['detail'] == "Inter-branch" and account_mappings_acc:
                rule['account'] = account_mappings_acc['inter_branch_account']

    # frappe.throw(f'{rule_list}')

    # Printing the updated transactions
    accounts = []
    for rule in rule_list:
        if inter_branch is False and rule["detail"] == "Inter-branch":
            continue
        if overdraft == 0 and rule["detail"] == "Overdraft":
            continue

        branch = doc.branch

        company = doc.company

        if inter_branch is True:
            if rule['branch'] == "Account":
                branch = doc.account_branch

        cost_center = mfis.get_default_cost_center(company=company, branch=branch)

        account = {
            "amount": rule['amount'],
            "credit": rule['amount'] if rule["entry_type"] == "credit" else 0,
            "debit": rule['amount'] if rule["entry_type"] != "credit" else 0,
            "account": rule['account'],
            "branch": branch,
            "cost_center": cost_center
        }

        accounts.append(account)

    # frappe.throw(f'{accounts}')

    return accounts


def get_account_mapping(doc, saving_product):
    account_mappings = frappe.db.sql("""
            SELECT overdraw_account, portfolio_account, inter_branch_account, branch
            FROM `tabSaving Product Accounts` as account
            WHERE branch = %(branch)s
            and account.parent = %(saving_product)s
            LIMIT 1
            """, {
        "branch": doc.branch,
        "saving_product": saving_product
    }, as_dict=True)
    return account_mappings
