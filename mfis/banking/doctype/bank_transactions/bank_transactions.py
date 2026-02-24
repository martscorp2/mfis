# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from mfis.banking.doctype.banking_account.banking_account import get_balance, update_overdraft


class BankTransactions(Document):
    def validate(self):
        self.validate_company()
        if self.created_by is None:
            self.created_by = frappe.session.user

        if self.posting_date is None:
            self.posting_date = frappe.utils.now()

    def on_submit(self):
        update_account_balance(self)
        update_overdraft_value(self)

    def validate_company(self):
        if self.get('Company', None) is None:
            company = frappe.get_cached_value("Branch", self.get('branch'), "company") or None

            if company is None:
                frappe.throw("Company is mandatory")

            self.update({"company": company})


def update_account_balance(doc, method=None):
    from frappe.query_builder.functions import _sum

    total_deposits_derived = _sum("Bank Transactions", "amount", filters={
        "docstatus": 1,
        "account": doc.account,
        "type": "Deposit"
    })

    total_withdrawals_derived = _sum("Bank Transactions", "amount", filters={
        "docstatus": 1,
        "account": doc.account,
        "type": "Withdraw"
    })

    balance = get_balance(doc.account)

    frappe.db.set_value("Banking Account", doc.account, {
        'withdraws_derived': total_withdrawals_derived,
        'deposits_derived': total_deposits_derived,
        'balance_derived': balance
    })

    frappe.db.set_value("Bank Transactions", doc.name, 'balance', balance)
 

def update_overdraft_value(doc, method=None):
    update_overdraft(doc.account)


def create_bank_transaction(type="Deposit", amount=0, account=None, **kwargs):
    if account is not None:
        transaction = frappe.get_doc({
            "doctype": "Bank Transactions",
            "type": type,
            "account": account,
            "amount": amount,
            "created_by": frappe.session.user,
            "reference": kwargs.get("reference", ""),
            "narration": kwargs.get("narration", ""),
            "posting_date": kwargs.get("posting_date", frappe.utils.now()),
            "transfer": kwargs.get("transfer", None)
        })

        transaction.save()
        transaction.submit()


def create_transfer_transactions(doc, method=None):
    # if doc.type == "Transfer":
    # frappe.throw(f'{doc}')
    frappe.enqueue(
        method=create_bank_transaction,
        queue="short",
        timeout=300,
        account=doc.from_account,
        now=False,
        type="Withdraw",
        amount=doc.amount,
        reference=f'transfer-{doc.name}',
        narration=f"Transfer to {doc.to_account}",
        posting_date=doc.posting_date,
        transfer=doc.name
    )

    # create_bank_transaction(
    #     type="Withdraw",
    #     account=doc.from_account,
    #     amount=doc.amount,
    #     reference=f'transfer-{doc.name}',
    #     narration=f"Transfer to {doc.to_account}",
    #     posting_date=doc.posting_date)

    frappe.enqueue(
        method=create_bank_transaction,
        queue="short",
        timeout=300,
        now=False,
        account=doc.to_account,
        type="Deposit",
        amount=doc.amount,
        reference=f'transfer-{doc.name}',
        narration=f"Transfer to {doc.to_account}",
        posting_date=doc.posting_date,
        transfer=doc.name
    )

    # create_bank_transaction(type="Deposit",
    #                         account=doc.to_account,
    #                         amount=doc.amount,
    #                         reference=f'transfer-{doc.name}',
    #                         narration=f"Transfer to {doc.to_account}",
    #                         posting_date=doc.posting_date)
