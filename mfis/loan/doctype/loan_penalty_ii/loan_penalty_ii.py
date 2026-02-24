# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe 
# import frappe
from frappe.model.document import Document
from frappe.utils import flt
from mfis.mfis.doctype.loan_application_plus.loan_application_plus import update_loan_payment


class LoanPenaltyII(Document):
    def on_submit(self):
        dd=55
        #  create_loan_transaction(self)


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
        'loan_penalty2': doc.name,
        'penalties_repaid_derived': doc.amount
    })

    transaction.insert(ignore_permissions=True)
    transaction.flags.ignore_permissions = True
    transaction.submit()

    doc.transaction = transaction.name
    doc.save()



