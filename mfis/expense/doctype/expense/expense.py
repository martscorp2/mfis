# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
from frappe import _dict, _
import frappe
from frappe.model.document import Document
from frappe.utils import flt, get_link_to_form
from mfis import get_default_cost_center
from mfis.accounts.general_ledger import make_gl_entries


class Expense(Document):
    def on_submit(self):
        if self.approval_status == "Draft":
            frappe.throw(_("""Approval Status must be 'Approved' or 'Rejected'"""))

        self.make_gl_entries()

    def on_cancel(self):
        self.ignore_linked_doctypes = ("GL Entry")
        if self.payable_account:
            self.make_gl_entries(cancel=True)

    def make_gl_entries(self, cancel=False):
        if flt(self.grand_total) > 0:
            gl_entries = self.get_gl_entries()
            make_gl_entries(gl_entries, cancel)

    def get_gl_entries(self):
        gl_entry = []
        # self.validate_account_details()

        # payable entry
        if self.grand_total:
            gl_entry.append(
                _dict(
                    {
                        "account": self.payable_account,
                        "credit": self.grand_total,
                        "against": ",".join([d.default_account for d in self.expenses]),
                        "party_type": "Employee",
                        "party": self.employee,
                        "against_voucher_type": self.doctype,
                        "against_voucher": self.name,
                        "cost_center": self.cost_center,
                        "branch": self.branch,
                        "posting_date": self.posting_date,
                        "voucher_type": self.doctype,
                        "voucher_no": self.name
                    },
                    item=self,
                )
            )

        # expense entries
        for data in self.expenses:
            gl_entry.append(
                _dict(
                    {
                        "account": data.default_account,
                        "debit": data.amount,
                        "against": self.employee,
                        "cost_center": self.cost_center,
                        "branch": self.branch,
                        "posting_date": self.posting_date,
                        "voucher_type": self.doctype,
                        "voucher_no": self.name,
                    },
                )
            )

        if self.is_paid == 1 and self.grand_total:
            # payment entry
            payment_account = self.payment_account

            gl_entry.append(
                _dict(
                    {
                        "account": payment_account,
                        "credit": self.grand_total,
                        "against": self.employee,
                        "cost_center": self.cost_center,
                        "branch": self.branch,
                        "posting_date": self.posting_date,
                        "voucher_type": self.doctype,
                        "voucher_no": self.name,
                    },
                    item=self,
                )
            )

            gl_entry.append(
                _dict(
                    {
                        "account": self.payable_account,
                        "party_type": "Employee",
                        "party": self.employee,
                        "against": payment_account,
                        "debit": self.grand_total,
                        "debit_in_account_currency": self.grand_total,
                        "voucher_type": self.doctype,
                        "voucher_no": self.name,
                        "posting_date": self.posting_date,
                        "cost_center": self.cost_center,
                        "branch": self.branch,
                    },
                    item=self,
                )
            )

        return gl_entry


@frappe.whitelist()
def get_expense_claim_account_and_cost_center(expense_claim_type, branch):
    data = get_expense_claim_account(expense_claim_type, branch)

    cost_center = get_default_cost_center(branch)

    return {"account": data.get("account"), "cost_center": cost_center}


@frappe.whitelist()
def get_expense_claim_account(expense_claim_type, branch):
    account = frappe.db.get_value(
        "Expense Account", {"parent": expense_claim_type, "branch": branch}, "default_account"
    )
    if not account:
        frappe.throw(
            _("Set the default account for the {0} {1}").format(
                frappe.bold("Expense Type"), get_link_to_form("Expense Type", expense_claim_type)
            )
        )

    return {"account": account}


@frappe.whitelist()
def mark_paid(**kwargs):
    # frappe.throw(f"{kwargs}")
    doc = frappe.get_doc("Expense", kwargs.get('expense'))

    payment_account = frappe.db.get_value("Banking Account", kwargs.get('payment_mode'), 'chart_of_account')
    gl_entry = []
    if doc.grand_total and payment_account:
        gl_entry.append(
            _dict(
                {
                    "account": doc.payable_account,
                    "debit": doc.grand_total,
                    "against": ",".join([d.default_account for d in doc.expenses]),
                    "party_type": "Employee",
                    "party": doc.employee,
                    "against_voucher_type": doc.doctype,
                    "against_voucher": doc.name,
                    "cost_center": doc.cost_center,
                    "branch": doc.branch,
                    "posting_date": doc.posting_date,
                    "voucher_type": doc.doctype,
                    "voucher_no": doc.name
                },
                item=doc,
            )
        )

        # payment entry

        gl_entry.append(
            _dict(
                {
                    "account": payment_account,
                    "credit": doc.grand_total,
                    "against": doc.employee,
                    "cost_center": doc.cost_center,
                    "branch": doc.branch,
                    "posting_date": doc.posting_date,
                    "voucher_type": doc.doctype,
                    "voucher_no": doc.name,
                },
                item=doc,
            )
        )

        make_gl_entries(gl_entry)
    frappe.db.set_value("Expense", doc.name, {
        'is_paid': 1,
        'payment_mode': kwargs.get("payment_mode"),
        'expense_approver': kwargs.get("expense_approver"),
        'payment_account': payment_account
    })
