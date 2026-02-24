# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe
import frappe
from frappe.model.document import Document
from frappe.utils import flt
from mfis.banking.doctype.bank_transactions.bank_transactions import create_transfer_transactions

from mfis.accounts.general_ledger import make_gl_entries
from mfis import get_default_cost_center


class BankTransfer(Document):
    def on_submit(self):
        create_transfer_transactions(self)
        update_float_request(self)
        self.make_gl_entries()

    def on_cancel(self):
        self.ignore_linked_doctypes = ("GL Entry")
        self.make_gl_entries(cancel=True)

    def make_gl_entries(self, cancel=False):
        if flt(self.amount) > 0:
            gl_entries = get_gl_entries(self)

            make_gl_entries(gl_entries, cancel)


def update_float_request(doc, method=None):
    if doc.float_request:
        frappe.db.set_value("Float Request", doc.float_request, {
            "is_completed": 1,
            "transfer": doc.name
        })


def get_gl_entries(doc):
    gl_entry = []

    credit_account, cr_branch = frappe.db.get_value("Banking Account", doc.from_account, ["chart_of_account", "branch"])
    debit_account, db_branch = frappe.db.get_value("Banking Account", doc.to_account, ["chart_of_account", "branch"])

    if cr_branch == doc.branch:
        frappe.throw(f'{credit_account} account is not an account for branch {doc.branch}')

    if db_branch == doc.branch:
        frappe.throw(f'{credit_account} account is not an account for branch {doc.branch}')

    if credit_account is None or debit_account is None:
        return

    cost_center = get_default_cost_center(doc.branch)
    gl_entry.append(
        frappe._dict(
            {
                "account": credit_account,
                "credit": doc.amount,
                "against": debit_account,
                "party_type": "Banking Account",
                "party": doc.from_account,
                "cost_center": cost_center,
                "branch": doc.branch,
                "posting_date": doc.posting_date,
                "voucher_type": doc.doctype,
                "voucher_no": doc.name
            },
            item=doc,
        )
    )

    gl_entry.append(
        frappe._dict(
            {
                "account": debit_account,
                "debit": doc.amount,
                "against": debit_account,
                "party_type": "Banking Account",
                "party": doc.to_account,
                "cost_center": cost_center,
                "branch": doc.branch,
                "posting_date": doc.posting_date,
                "voucher_type": doc.doctype,
                "voucher_no": doc.name
            },
            item=doc,
        )
    )

    return gl_entry
