# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import cint, flt
from mfis.mfis.doctype.loan_application_plus.loan_application_plus import LoanApplicationPlus
from mfis.loan.doctype.loan_charge.loan_charge import get_charges
from mfis.loan.doctype.loan_disbursement.loan_disbursement import savings_transaction


class LoanClosure(Document):

    def validate(self):
        self.validate_account_balance()

    def on_submit(self):
        create_loan_repayments(self)
        refund_deposit(self)
        # withdraw_balance(self)

    def validate_account_balance(self):
        loan = frappe.get_doc("Loan Application Plus", self.loan)

        refundable = get_refundable_amount(loan)

        balance = frappe.db.get_value("Savings Account", loan.account_number, "available_balance_derived")

        balance += refundable

        if cint(self.balance) > cint(balance):
            frappe.throw(f"Account balance {balance} is insufficient to complete this transaction")


def get_refundable_amount(loan):
    amount = 0

    approval_amount, charges = get_charges(loan_product=loan.loan_product, charge_time_type_name="Loan Approval",
                                           transaction_amount=loan.principal, refundable=1, branch=loan.branch)

    amount += flt(approval_amount)

    disbursment_amount, charges = get_charges(loan_product=loan.loan_product, charge_time_type_name="Disbursement",
                                              transaction_amount=loan.principal, refundable=1,
                                              branch=loan.branch)

    amount += flt(disbursment_amount)

    return amount


def refund_deposit(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)

    amount = get_refundable_amount(loan)

    savings_transaction(
        date=doc.closure_date,
        doc=loan,
        amount=amount,
    )


def withdraw_balance(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)

    amount = doc.balance

    savings_transaction(
        date=doc.closure_date,
        doc=loan,
        amount=amount,
        trans_type="Withdraw"
    )


def create_loan_repayments(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    principal = loan.principal_outstanding_derived
    interest_to_pay = doc.interest_to_pay
    interest = loan.interest_outstanding_derived
    penalties = loan.penalties_outstanding_derived
    fees = loan.fees_outstanding_derived
    balance = doc.balance

    interest_to_waive = interest - interest_to_pay

    waive_interest = frappe.get_doc({
        'doctype': "Waive Loan",
        "loan": doc.loan,
        "waive_type": "Interest",
        "date": doc.closure_date,
        "amount": interest_to_waive,
        "notes": f"Loan {doc.loan} closure",
    })

    waive_interest.insert()
    waive_interest.submit()

    transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Repayment"})

    transaction = frappe.get_doc({
        'doctype': 'Loan Transaction',
        'loan': doc.loan,
        'transaction_type': transaction_type,
        'created_by': frappe.session.user,
        'branch': doc.branch,
        'amount': balance,
        'credit': balance,
        'reference': f'loan-closure-{doc.loan}',
        'description': f'Loan {doc.loan} closure',
        'created_on': doc.closure_date,
        'status': 'Approved',
        'payment_method': "Savings Account",
        'principal_repaid_derived': principal,
        'interest_repaid_derived': interest_to_pay,
        'fees_repaid_derived': fees,
        'penalties_repaid_derived': penalties
    })

    transaction.insert()
    transaction.submit()

    frappe.db.set_value("Loan", doc.loan, "status", "Closed")
