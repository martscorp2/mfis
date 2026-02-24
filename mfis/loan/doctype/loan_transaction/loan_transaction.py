# Copyright (c) 2022, Abbey and contributors
# For license information, please see license.txt

import frappe
import mfis
from frappe.model.document import Document
from frappe.utils import now, cint
from frappe.utils import today
from frappe.utils.background_jobs import enqueue
from mfis.accounts.general_ledger import make_gl_entries, make_reverse_gl_entries
from mfis.mfis.doctype.loan_application_plus.loan_application_plus import update_loan_payment


class LoanTransaction(Document):
    def validate(self):
        self.validate_created_on()
        self.validate_account_balance()

    def validate_created_on(self):
        if self.created_on is None:
            self.created_on = now()

        # if self.created_on > today():
        # 	frappe.throw("Date can not be greater than today")

    def autoname(self):
        if self.external_id:
            self.name = str(self.external_id)

    def on_cancel(self):
        # super(SavingTransaction, self).on_cancel()

        self.make_gl_entries_on_cancel()

    def make_gl_entries_on_cancel(self):
        if frappe.db.sql(
                """select name from `tabGL Entry` where voucher_type=%s
                and voucher_no=%s""",
                (self.doctype, self.name),
        ):
            self.make_gl_entries()

    def validate_account_balance(self):
        transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Repayment"})
        if self.payment_method == "Savings Account" and self.transaction_type == transaction_type:
            account_number = frappe.db.get_value("Loan Application Plus", self.loan, 'account_number')
            savings_account = frappe.get_doc("Savings Account", account_number)

            if savings_account is None:
                frappe.throw("Invalid account")

            if savings_account.available_balance() < self.amount:
                frappe.throw(f"Insufficient Account balance on {savings_account}")

    def make_gl_entries(self, gl_entries=None, from_repost=False):
        if self.docstatus == 2:
            make_reverse_gl_entries(voucher_type=self.doctype, voucher_no=self.name)

        self.ignore_linked_doctypes = (
            "GL Entry",
        )


def decline_repayment(doc, method):
    doc.status = "Declined"


def approve_transaction(doc, method):
    doc.status = "Approved"




def withdraw_from_savings(doc, method=None):
    loan_transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Repayment"})

    if doc.transaction_type == loan_transaction_type and doc.payment_method == "Savings Account":
        transaction_type = frappe.db.get_value("Saving Transaction Type", {"type_name": "Withdraw"})

        saving_transaction = frappe.get_doc({
            'doctype': 'Saving Transaction',
            'account': doc.account_number,
            'transaction_type': transaction_type,
            'posting_date': doc.created_on,
            'branch': doc.branch,
            'amount': doc.amount,
            'reference': f'loan-repayment-{doc.loan}',
            'description': f'Loan {doc.loan} repayment',
            'is_parent': 1,
            'allow_charges': 0,
            
            'loan_transaction': doc.name
        })

        saving_transaction.insert()
        saving_transaction.submit()


def update_loan_payments(doc, method=None):
    update_loan_payment(doc.loan)