# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe
# import frappe
from frappe.model.document import Document
from frappe.utils import flt
from mfis.mfis.doctype.loan_application_plus.loan_application_plus import update_loan_payment


class LoanPenalty(Document):
    def on_submit(self):
        create_loan_transaction(self)
        update_schedule(self)

    def on_cancel(self):
        undo_schedule_penalties(self)


def create_loan_transaction(doc, method=None):
    transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Apply Charges"})

    transaction = frappe.get_doc({
        'doctype': 'Loan Transaction2',
        'loan': doc.loan,
        'transaction_type': transaction_type,
        'created_by': frappe.session.user,
        'branch': doc.branch,
        'amount': doc.amount,
        'debit': doc.amount,
        'reference': f'{doc.name}-add-penalty',
        'description': f'{doc.name} add penalty',
        'created_on': doc.created_on,
        'status': 'Approved',
        'payment_method': 'Cash',
        'loan_penalty': doc.name,
        'penalties_repaid_derived': doc.amount
    })

    transaction.insert(ignore_permissions=True)
    transaction.flags.ignore_permissions = True
    transaction.submit()

    doc.transaction = transaction.name

    doc.save()


def update_schedule(doc, method=None):
    schedule = frappe.get_doc("Loan  Repayment Schedules", doc.schedule)
    schedule.penalties = doc.amount
    total_due = update_total_due(schedule, doc.amount)
    schedule.total_due = total_due
    schedule.save()
    update_loan_payment(doc.loan)


def undo_schedule_penalties(doc, method=None):
    schedule = frappe.get_doc("Loan  Repayment Schedules", doc.schedule)
    schedule.penalties = 0
    total_due = schedule.total_due - doc.amount
    schedule.total_due = total_due
    schedule.save()
    update_loan_payment(doc)


def update_total_due(schedule, penalty):
    total_due = flt(schedule.total_due)
    total_due += penalty
    return total_due
