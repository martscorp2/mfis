# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document
import frappe
from frappe.query_builder.functions import _sum
from mfis.loan import loan_calculator


class LoanReschedule(Document):

    def validate(self):
        self.validate_schedule()

    def on_submit(self):
        reschedule_loan(self)

    def validate_schedule(self):
        exists = frappe.db.exists("Loan  Repayment Schedules", {
            "loan": self.loan,
            "due_date": self.from_date
        })

        if exists is None:
            frappe.throw(f"No installment for {self.from_date}")


def reschedule_loan(doc, method=None):
    filters = {"loan": doc.loan}
    principal = get_sums(filters, "principal")

    filters["due_date"] = ['<', doc.from_date]

    principal_before = get_sums(filters, "principal")

    reschedule_principal = principal - principal_before

    next_payment_date = doc.rescheduled_first_payment_date or frappe.db.get_value('Loan  Repayment Schedules',
                                                                                  {"loan": doc.loan,
                                                                                   "due_date": [">=", doc.from_date]},
                                                                                  'due_date')

    payment_from_date = doc.rescheduled_on_date

    period = frappe.db.count("Loan  Repayment Schedules", filters={
        "loan": doc.loan,
        "due_date": ['>=', doc.from_date]
    })

    period += int(doc.extra_installments)

    frappe.db.delete("Loan  Repayment Schedules", {
        "loan": doc.loan,
        "due_date": ['>=', doc.from_date]
    })

    loan_name, branch, interest_rate = frappe.db.get_value("Loan Application Plus", doc.loan, ['name', 'branch', 'interest_rate'])

    schedules, loan_details = loan_calculator.calculate_schedule(loan_name, 'loan',
                                                                 interest=doc.interest_rate or interest_rate,
                                                                 principal=reschedule_principal,
                                                                 loan_term=period,
                                                                 expected_first_payment=next_payment_date,
                                                                 expected_disbursement_date=payment_from_date)

    for schedule in schedules:
        repayment_schedule = frappe.get_doc({
            'doctype': 'Loan  Repayment Schedules',
            'loan': loan_name,
            'from_date': schedule.get('from_date'),
            'due_date': schedule.get('due_date'),
            'fees': schedule.get('fees'),
            'interest': schedule.get('interest'),
            'interest_due': schedule.get('interest_due'),
            'principal': schedule.get('principal'),
            # 'principal_due': schedule.get('principal_due'),
            'total_due': schedule.get('total_due'),
            'balance': schedule.get('balance'),
            'branch': branch
        })

        repayment_schedule.insert()


# TODO: reschedule charges


def get_sums(filters, item):
    return _sum("Loan  Repayment Schedules", str(item), filters)
