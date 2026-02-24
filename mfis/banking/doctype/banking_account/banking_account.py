# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.query_builder.functions import _sum

class BankingAccount(Document):
    pass


def get_balance(account):
    conditions = {
        "account": account,
        "docstatus": 1,
        "type": "Deposit"
    }
    banking_account = frappe.get_doc("Banking Account", account)

    if banking_account is None:
        frappe.throw("Invalid account")

    opening_balance = banking_account.opening_balance

    deposits = _sum("Bank Transactions", "amount", filters=conditions)

    conditions["type"] = "Withdraw"

    withdraws = _sum("Bank Transactions", "amount", filters=conditions)

    balance = opening_balance + deposits

    balance -= withdraws

    return balance


@frappe.whitelist()
def update_overdraft(account):
    overdraft = calculate_overdraft(account)

    frappe.db.set_value("Banking Account", account, 'overdraw', overdraft)


def calculate_overdraft(account):
    balance = get_balance(account)

    overdraft = 0
    if balance < 0:
        overdraft = abs(get_balance(account))

    return overdraft
