import frappe
from frappe.desk.page.setup_wizard.setup_wizard import make_records


def execute():
    get_saving_rules()


def get_saving_rules():
    rules = [
        {
            "transaction_type": "deposit",
            "transaction_type_name": "Deposit",
            "accounts": [
                {
                    "detail": "Total",
                    "entry_type": "credit",
                    "account": "portfolio_account",
                    "branch": "Account"
                },
                {
                    "detail": "Total",
                    "entry_type": "debit",
                    "account": "cash",
                    "branch": "Transaction"
                },
                {
                    "detail": "Inter-branch",
                    "entry_type": "debit",
                    "account": "cash",
                    "branch": "Transaction"
                },
                {
                    "detail": "Inter-branch",
                    "entry_type": "credit",
                    "account": "inter_branch_account",
                    "branch": "Transaction"
                },
            ]
        },
        {
            "transaction_type": "withdraw",
            "transaction_type_name": "Withdraw",
            "accounts": [
                {
                    "detail": "Total",
                    "entry_type": "debit",
                    "account": "portfolio_account",
                    "branch": "Account"
                },
                {
                    "detail": "Total",
                    "entry_type": "credit",
                    "account": "cash",
                    "branch": "Transaction"
                },
                {
                    "detail": "Inter-branch",
                    "entry_type": "credit",
                    "account": "cash",
                    "branch": "Transaction"
                },
                {
                    "detail": "Inter-branch",
                    "entry_type": "debit",
                    "account": "inter_branch_account",
                    "branch": "Transaction"
                },
            ]
        },
        {
            "transaction_type": "apply_charge",
            "transaction_type_name": "Apply Charge",
            "accounts": [
                {
                    "detail": "Total",
                    "entry_type": "debit",
                    "account": "portfolio_account",
                    "branch": "Account"
                },
                {
                    "detail": "Total",
                    "entry_type": "credit",
                    "account": "income_account",
                    "branch": "Transaction"
                }
            ]
        },
    ]

    for rule in rules:
        transaction_type = frappe.db.get_value("Saving Transaction Type", {"alias_name": rule.get('transaction_type')}, "name")

        rule.update({
            "transaction_type": transaction_type,
            "doctype": "Saving Accounting Rule"
        })

    make_records(rules)
