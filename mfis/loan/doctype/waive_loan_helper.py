import frappe
from mfis.loan.doctype.loan_transaction.loan_transaction import update_loan_payments


def waive_loan(doc, schedule_type=None):
    if schedule_type is None:
        schedule_type = ["interest", "fees", "penalties"]

    fields = [
        "from_date",
        "interest",
        "interest_due",
        "interest_repaid_derived",
        "interest_written_off_derived",
        "interest_waived_derived",
        "total_due",
        "name",
        "fees",
        "fees_repaid_derived",
        "fees_written_off_derived",
        "fees_waived_derived",
        "penalties",
        "penalties_repaid_derived",
        "penalties_written_off_derived",
        "penalties_waived_derived",

    ]

    amount = doc.amount

    repayment_schedules = frappe.db.get_list("Loan  Repayment Schedules",
                                             filters={
                                                 'loan': doc.loan,
                                                 'total_due': ['>', 0]
                                             }, fields=fields, order_by="name asc")

    update_schedule(amount, repayment_schedules, schedule_type)

    create_waive_transaction(amount, doc, schedule_type)


def create_waive_transaction(amount, doc, schedule_type):
    branch = frappe.db.get_value('Loan', doc.loan, 'branch')
    if "interest" in schedule_type:
        transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Waive Interest"})
        reference = f'waive-interest-{doc.loan}'
        description = f'Waive interest {doc.loan}'
    else:
        transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Waive Charges"})
        reference = f'waive-charges-{doc.loan}'
        description = f'Waive charges {doc.loan}'

    transaction = frappe.get_doc({
        'doctype': 'Loan Transaction',
        'loan': doc.loan,
        'transaction_type': transaction_type,
        'created_by': frappe.session.user,
        'branch': branch,
        'amount': float(amount),
        'credit': amount,
        'reference': reference,
        'description': description,
        'created_on': doc.date,
        'status': 'Approved',
    })
    transaction.insert()
    transaction.submit()

    update_loan_payments(transaction)


def update_schedule(amount, repayment_schedules, schedule_type):
    if repayment_schedules:
        for repayment in repayment_schedules:
            repayment_schedule = frappe.get_doc('Loan  Repayment Schedules', repayment.name)

            if "interest" in schedule_type:
                interest = repayment_schedule.interest_due - repayment_schedule.interest_written_off_derived - repayment_schedule.interest_repaid_derived - repayment_schedule.interest_waived_derived

                if interest <= 0:
                    continue

                if repayment_schedule.interest_due == repayment_schedule.interest_repaid_derived:
                    continue

                if amount >= interest:
                    repayment_schedule.interest_waived_derived = repayment_schedule.interest_waived_derived + interest

                    amount = amount - interest

                else:
                    repayment_schedule.interest_waived_derived = repayment_schedule.interest_waived_derived + amount

                    amount = 0

                repayment_schedule.total_due = repayment_schedule.total_due - repayment_schedule.interest_waived_derived

            if "fees" in schedule_type:
                fees = repayment_schedule.fees - repayment_schedule.fees_written_off_derived - repayment_schedule.fees_repaid_derived - repayment_schedule.fees_waived_derived

                if fees <= 0:
                    continue

                if repayment_schedule.fees == repayment_schedule.fees_repaid_derived:
                    continue

                if amount >= fees:
                    repayment_schedule.fees_waived_derived = repayment_schedule.fees_waived_derived + fees

                    amount = amount - fees

                else:
                    repayment_schedule.fees_waived_derived = repayment_schedule.fees_waived_derived + amount

                    amount = 0

                repayment_schedule.total_due = repayment_schedule.total_due - repayment_schedule.fees_waived_derived

            if "penalties" in schedule_type:
                penalties = repayment_schedule.penalties - repayment_schedule.penalties_written_off_derived - repayment_schedule.penalties_repaid_derived - repayment_schedule.penalties_waived_derived

                if penalties <= 0:
                    continue

                if repayment_schedule.penalties == repayment_schedule.penalties_repaid_derived:
                    continue

                if amount >= penalties:
                    repayment_schedule.penalties_waived_derived = repayment_schedule.penalties_waived_derived + penalties

                    amount = amount - penalties

                else:
                    repayment_schedule.penalties_waived_derived = repayment_schedule.penalties_waived_derived + amount

                    amount = 0

            repayment_schedule.save()

            if amount <= 0:
                break

    return amount
