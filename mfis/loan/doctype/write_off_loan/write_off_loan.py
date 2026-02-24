# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.query_builder.functions import _sum, Sum
from mfis.mfis.doctype.loan_application_plus.loan_application_plus import get_loan_balances
from mfis.loan.doctype.write_off_helper import write_off


class WriteOffLoan(Document):
    def on_submit(self):
        write_off_loan(self)


def write_off_loan(doc, method=None):
    # balance = 0
    # arrears = get_loan_balances(doc.loan)
    #
    # principal = arrears.get("principal_arrear")
    # interest = arrears.get("interest_arrear")
    # fees = arrears.get("fees_arrear")
    # penalties = arrears.get("penalties_arrear")

    write_off(doc)


    #
    # balance = balance + principal + interest + fees + penalties
    #
    # branch = frappe.db.get_value('Loan', doc.loan, 'branch')
    #
    # transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Write Off"})
    #
    # transaction = frappe.get_doc({
    #     'doctype': 'Loan Transaction',
    #     'loan': doc.loan,
    #     'transaction_type': transaction_type,
    #     'created_by': frappe.session.user,
    #     'branch': branch,
    #     'amount': float(balance),
    #     'credit': balance,
    #     'reference': f'write-off-{doc.loan}',
    #     'description': f'Write off {doc.loan}',
    #     'created_on': doc.date,
    #     'status': 'Approved',
    # })
    #
    # transaction.insert()
    # transaction.submit()
    #
    # frappe.db.set_value('Write Off Loan', doc.name, {
    #     'balance': balance,
    #     'principal': principal,
    #     'interest': interest,
    #     'fees': fees,
    #     'penalties': penalties,
    #     'loan_transaction': transaction.name
    # })
    #
    # frappe.db.set_value('Loan', doc.loan, 'status', 'Written Off')


def get_repayment_details(doc):
    repayments = frappe.qb.DocType('Loan  Repayment Schedules')
    query = (frappe.qb.from_(repayments)
             .where(repayments.loan == doc.loan)
             .select(Sum(repayments.principal, 'principal'),
                     Sum(repayments.principal_written_off_derived, 'principal_written_off_derived'),
                     Sum(repayments.principal_repaid_derived, 'principal_repaid_derived'),
                     Sum(repayments.interest, 'interest'),
                     Sum(repayments.interest_written_off_derived, 'interest_written_off_derived'),
                     Sum(repayments.interest_repaid_derived, 'interest_repaid_derived'),
                     Sum(repayments.interest_waived_derived, 'interest_waived_derived'),
                     Sum(repayments.fees, 'fees'), Sum(repayments.fees_written_off_derived, 'fees_written_off_derived'),
                     Sum(repayments.fees_repaid_derived, 'fees_repaid_derived'),
                     Sum(repayments.fees_waived_derived, 'fees_waived_derived'), Sum(repayments.penalties, 'penalties'),
                     Sum(repayments.penalties_written_off_derived, 'penalties_written_off_derived'),
                     Sum(repayments.penalties_repaid_derived, 'penalties_repaid_derived'),
                     Sum(repayments.penalties_waived_derived, 'penalties_waived_derived'))
             )
    results = query.run(as_dict=True)

    return results[0]


def get_totals(doc, item=None):
    query_filters = {
        "loan": doc.loan,
    }
    principal = _sum("Loan  Repayment Schedules", str(item), query_filters)
