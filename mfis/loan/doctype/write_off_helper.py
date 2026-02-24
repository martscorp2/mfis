import frappe
from frappe.query_builder.functions import _sum
from mfis.mfis.doctype.loan_application_plus.loan_application_plus import get_loan_balances
from mfis.loan.doctype.loan_transaction.loan_transaction import update_loan_payments


def write_off(doc, schedule_type=None):
    frappe.throw("fff")
    if schedule_type is None:
        schedule_type = ["interest", "principal", "fees", "penalties"]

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
        "principal",
        "principal_repaid_derived",
        "principal_written_off_derived",
    ]

    repayment_schedules = frappe.db.get_list("Loan  Repayment Schedules",
                                             filters={
                                                 'total_due': ['>', 0],
                                                 'loan': doc.loan
                                             }, fields=fields, order_by="name asc")

    amount = _sum("Loan  Repayment Schedules",
                  fieldname="total_due",
                  filters={
                      'total_due': ['>', 0],
                      'loan': doc.loan
                  })

    arrears = get_loan_balances(doc.loan)

    principal = arrears.get("principal_arrear")
    interest = arrears.get("interest_arrear")
    fees = arrears.get("fees_arrear")
    penalties = arrears.get("penalties_arrear")

    frappe.db.set_value('Write Off Loan', doc.name, {
        'balance': amount,
        'principal': principal,
        'interest': interest,
        'fees': fees,
        'penalties': penalties,
    })

    update_schedule(amount, repayment_schedules, schedule_type)

    create_write_off_transaction(amount, doc, principal, interest, fees, penalties)


def create_write_off_transaction(amount, doc, principal, interest, fees, penalties):
    branch = frappe.db.get_value('Loan', doc.loan, 'branch')

    transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Write Off"})
    reference = f'write-off-{doc.loan}'
    description = f'Write off {doc.loan}'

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
        'principal_repaid_derived': principal,
        'interest_repaid_derived': interest,
        'fees_repaid_derived': fees,
        'penalties_repaid_derived': penalties
    })
    transaction.insert()
    transaction.submit()
    frappe.db.set_value('Loan', doc.loan, 'status', 'Written Off')

    frappe.db.set_value("Write Off Loan", doc.name, {
        'loan_transaction': transaction.name
    })

    update_loan_payments(transaction)


def update_schedule(amount, repayment_schedules, schedule_type):
    n = 0
    if repayment_schedules:
        for repayment in repayment_schedules:
            n += 1
            repayment_schedule = frappe.get_doc('Loan  Repayment Schedules', repayment.name)

            # if "principal" in schedule_type:
            principal = repayment_schedule.principal - repayment_schedule.principal_written_off_derived - repayment_schedule.principal_repaid_derived

            if principal > 0:

                if amount >= principal:
                    repayment_schedule.principal_written_off_derived = repayment_schedule.principal_written_off_derived + principal

                    amount = amount - principal

                else:
                    repayment_schedule.principal_written_off_derived = repayment_schedule.principal_written_off_derived + amount

            interest = repayment_schedule.interest_due - repayment_schedule.interest_written_off_derived - repayment_schedule.interest_repaid_derived - repayment_schedule.interest_waived_derived

            if interest > 0:
                # if repayment_schedule.interest_due == repayment_schedule.interest_repaid_derived:
                #     continue

                if amount >= interest:
                    repayment_schedule.interest_written_off_derived = repayment_schedule.interest_written_off_derived + interest

                    amount = amount - interest

                else:
                    repayment_schedule.interest_written_off_derived = repayment_schedule.interest_written_off_derived + amount

            fees = repayment_schedule.fees - repayment_schedule.fees_written_off_derived - repayment_schedule.fees_repaid_derived - repayment_schedule.fees_waived_derived

            if fees > 0:

                # if repayment_schedule.fees_due == repayment_schedule.fees_repaid_derived:
                #     continue

                if amount >= fees:
                    repayment_schedule.fees_written_off_derived = repayment_schedule.fees_written_off_derived + fees

                    amount = amount - fees

                else:
                    repayment_schedule.fees_written_off_derived = repayment_schedule.fees_written_off_derived + amount

                    # amount = 0

            penalties = repayment_schedule.penalties - repayment_schedule.penalties_written_off_derived - repayment_schedule.penalties_repaid_derived - repayment_schedule.penalties_waived_derived

            if penalties > 0:

                # if repayment_schedule.penalties_due == repayment_schedule.penalties_repaid_derived:
                #     continue

                if amount >= penalties:
                    repayment_schedule.penalties_written_off_derived = repayment_schedule.penalties_written_off_derived + penalties

                    amount = amount - penalties

                else:
                    repayment_schedule.penalties_written_off_derived = repayment_schedule.penalties_written_off_derived + amount

                    # amount = 0

            repayment_schedule.total_due = 0
            repayment_schedule.save()

            if amount <= 0:
                break

    return amount
