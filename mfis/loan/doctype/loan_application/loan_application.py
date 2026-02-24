# Copyright (c) 2022, Abbey and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document

import frappe
import json

import mfis.loan.loan_calculator as loan_calculator

import mfis.savings.doctype.saving_transaction.saving_transaction as saving_transaction
from frappe.utils import today

from mfis.loan.doctype.loan_charge.loan_charge import get_charges as get_loan_charges


def get_loan_application_charges(doc):
    amount, loan_charges = get_loan_charges(loan_product=doc.loan_product, charge_time_type_name="Loan Application",
                                            transaction_amount=doc.principal, branch=doc.branch)
    return loan_charges, amount


class LoanApplication(Document):
    def validate(self):
        self.validate_company()
        self.validate_amount()
        self.validate_account()
        self.validate_days()

    # self.validate_application_fees()

    def validate_company(self):
        if self.get('company', None) is None:
            company = frappe.get_cached_value("Branch", self.get('branch'), "company") or None

            if company is None:
                frappe.throw("Company is mandatory")

            self.update({"company": company})

    def validate_amount(self):
        loan_product = frappe.db.get_value("Loan Product",
                                           self.loan_product,
                                           ["minimum_principal", "maximum_principal"],
                                           as_dict=1)
        if not loan_product:
            frappe.throw("Invalid Product")

        if self.principal > loan_product.maximum_principal:
            frappe.throw("Amount applied for is greater than maximum loan product amount")

        if self.principal < loan_product.minimum_principal:
            frappe.throw("Amount applied for is lower than minimum loan product amount")

    def validate_account(self):
        account = frappe.db.get_value("Savings Account",
                                      {'client': self.get('client'), 'status': ['IN', ['Active', 'Approved']]},
                                      ["name"],
                                      as_dict=1)

        if not account:
            frappe.throw("Invalid Account")

    def validate_days(self):
        loan_product = frappe.db.get_value("Loan Product",
                                           self.loan_product,
                                           ["minimum_loan_term", "maximum_loan_term"],
                                           as_dict=1)
        if not loan_product:
            frappe.throw("Invalid Product")

        if self.loan_term > loan_product.maximum_loan_term:
            frappe.throw("Loan term is greater than maximum loan product term")

        if self.loan_term < loan_product.minimum_loan_term:
            frappe.throw("Loan term is lower than minimum loan product term")

    def get_loan_application_fees_amount(self):
        amount = 0
        if frappe.db.exists("Loan Charge", {"charge_time_type_name": "Loan Application", "active": 1}):
            loan_charges, amount = get_loan_application_charges(self)

        return amount

    def on_change(self):

        self.application_fees = self.get_loan_application_fees_amount()


@frappe.whitelist()
def make_loan_application_fees(**kwargs):
    amount_paid = kwargs.get("amount")

    date = kwargs.get("date")

    loan_application = frappe.get_doc("Loan Application Plus", kwargs.get("loan_application"))

    amount, charges = get_loan_charges(loan_product=loan_application.loan_product,
                                       charge_time_type_name="Loan Application",
                                       transaction_amount=loan_application.principal, branch=loan_application.branch)

    if amount > 0:

        savings_account = frappe.get_doc("Savings Account", loan_application.account_number)
        balance_derived = savings_account.available_balance()

        savings_balance_before = balance_derived + amount

        if float(savings_balance_before) < float(amount):
            frappe.throw("Insufficient account balance")

    loan_application.is_paid = 1
    loan_application.save()

    frappe.msgprint("Charges paid successfully")


@frappe.whitelist()
def calculate_schedule(**kwargs):
    doc = json.loads(kwargs.get('doc'))

    loan_application = frappe.get_doc("Loan Application", doc.get('name'))

    disbursement_date = loan_application.get('expected_disbursement_date', today())

    frequency_type = frappe.get_cached_value("Loan Product", doc.get('loan_product'), 'repayment_frequency_type')

    frequency_type_string = str(frequency_type).lower()

    expected_first_payment = loan_application.get('expected_first_payment')

    if frequency_type_string == "days":
        expected_first_payment = frappe.utils.add_to_date(disbursement_date, days=0)
        # expected_first_payment = loan_application.get('expected_first_payment')

    elif frequency_type_string == "weeks":
        expected_first_payment = frappe.utils.add_to_date(disbursement_date, weeks=1)

    elif frequency_type_string == "months":
        expected_first_payment = frappe.utils.add_to_date(disbursement_date, months=1)

    loan_application.expected_first_payment = expected_first_payment

    loan_application.repayment_schedule = []

    loan_application.save()

    schedules, loan_details = loan_calculator.calculate_schedule(doc.get('name'))

    for schedule in schedules:
        loan_application.append("repayment_schedule", {
            'from_date': schedule.get('from_date'),
            'due_date': schedule.get('due_date'),
            'fees': schedule.get('fees'),
            'interest': schedule.get('interest'),
            'interest_due': schedule.get('interest_due'),
            'principal': schedule.get('principal'),
            # 'principal_due': schedule.get('principal_due'),
            'total_due': schedule.get('total_due'),
            'balance': schedule.get('balance')
        })

    loan_application.interest = float(loan_details['total_interest'])

    loan_application.maturity_date = loan_details['maturity_date']

    loan_application.fees = float(loan_details['total_fees'])

    loan_application.total_payment = float(loan_application.principal) + float(loan_details['total_fees']) + float(
        loan_details['total_interest'])

    loan_application.save()

    frappe.msgprint("Loan schedules generated")


def apply_loan_application_fees(doc, method=None):
    old_doc = doc.get_doc_before_save()

    if doc.status == "Approved" and old_doc.status in ["Review", "Pending"]:

        amount, charges = get_loan_charges(loan_product=doc.loan_product, charge_time_type_name="Loan Application",
                                           transaction_amount=doc.principal, branch=doc.branch)

        if amount > 0:
            savings_account = frappe.get_doc("Savings Account", doc.account_number)

            if savings_account is None:
                frappe.throw("Invalid account")

            if savings_account.actual_balance() < amount:
                frappe.throw("Insufficient Account balance")

        if len(charges) > 0:
            for charge in charges:
                frappe.db.delete("Saving Transaction", {
                    "account": doc.name,
                    "charge": charge.get('charge'),
                    'reference': f'{doc.name}-loan-application-charge',
                    'loan_application': doc.name
                })

            for charge in charges:
                # frappe.throw(f"{charge.get('charge')}")
                saving_transaction.make_charge_transaction(
                    account_number=doc.account_number,
                    date=frappe.utils.now(),
                    branch=doc.branch,
                    amount=charge.get('amount'),
                    charge=charge.get('charge'),
                    reference=f'{doc.name}-loan-application-charge',
                    charge_trans_type="Loan Charge",
                    loan_application=doc.name,
                    description=charge.get("charge_name")
                )

            doc.is_paid = 1
            doc.save()

        create_loan(doc)


def rollback_charge(doc, method=None):
    amount, charges = get_loan_charges(loan_product=doc.loan_product, charge_time_type_name="Loan Application",
                                       transaction_amount=doc.principal, branch=doc.branch)

    if len(charges) > 0:
        for charge in charges:
            frappe.db.delete("Saving Transaction", {
                "account": doc.name,
                "charge": charge.get('charge'),
                'reference': f'{doc.name}-loan-application-charge',
                'loan_application': doc.name
            })


@frappe.whitelist()
def create_loan(doc, method=None):
    loan = {
        "doctype": "Loan",
        "loan_application": doc.name,
        "loan_product": doc.get('loan_product'),
        "client": doc.get('client'),
        "loan_term": doc.get('loan_term'),
        "branch": doc.get('branch'),
        "company": doc.get('company'),
        "applied_amount": doc.get('principal'),
        "principal": doc.get('principal'),
        "client_account": doc.get('account_number'),
        "interest_rate": doc.get('interest_rate'),
        "expected_disbursement_date": today()
    }

    doc = frappe.get_doc(loan)

    doc.insert(ignore_permissions=True)
