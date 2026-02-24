import frappe
import json
import math

import mfis.loan.holidays as holidays
from frappe.utils import getdate

def determine_period_interest_rate(default_interest_rate, repayment_frequency_type, interest_rate_type,
                                   repayment_frequency=1, days_in_year=365, days_in_month=30, weeks_in_year=52, weeks_in_month=4):
    interest_rate = 4.0
    if repayment_frequency_type == "Days":
        if interest_rate_type == 'Year':
            interest_rate = interest_rate / days_in_year
        if interest_rate_type == 'Month':
            interest_rate = interest_rate / days_in_month
        if interest_rate_type == 'Week':
            interest_rate = interest_rate / 7

    elif repayment_frequency_type == "Weeks":
        if interest_rate_type == 'Year':
            interest_rate = interest_rate / weeks_in_year
        if interest_rate_type == 'Month':
            interest_rate = interest_rate / weeks_in_month
        if interest_rate_type == 'Day':
            interest_rate = interest_rate * 7

    elif repayment_frequency_type == "Months":
        if interest_rate_type == 'Year':
            interest_rate = interest_rate / 12
        if interest_rate_type == 'Week':
            interest_rate = interest_rate / weeks_in_month
        if interest_rate_type == 'Day':
            interest_rate = interest_rate * days_in_month

    elif repayment_frequency_type == "Years":
        if interest_rate_type == 'Month':
            interest_rate = interest_rate * 12
        if interest_rate_type == 'Week':
            interest_rate = interest_rate * weeks_in_year
        if interest_rate_type == 'Day':
            interest_rate = interest_rate * days_in_year

    return interest_rate * float(repayment_frequency) / 100

@frappe.whitelist()
def calculate_schedule(loan, doc_type='loan_application', **kwargs):
    doc = get_loan_document(loan, doc_type)
    interest_rate, applied_amount, loan_tenure, expected_first_payment, expected_disbursement_date = get_loan_details(doc, kwargs)

    loan_principal = applied_amount
    schedules = []
    balance = applied_amount

    loan_details = {
        'principal': loan_principal,
        'expected_disbursement_date': expected_disbursement_date
    }

    loan_type = get_loan_type(doc.get('loan_type'))
    frequency_type = loan_type.repayment_frequency_type

    interest_rate = determine_period_interest_rate(
        default_interest_rate=interest_rate,
        repayment_frequency_type=frequency_type,
        interest_rate_type=loan_type.interest_per,
        repayment_frequency=loan_type.repayment_frequency
    )

    period = calculate_period(loan_tenure, loan_type.repayment_frequency)

    pay_days, holiday_count = holidays.get_days(
        start_date=expected_first_payment,
        loan_term=period,
        loan_term_type=frequency_type,
        disbursement_date=expected_disbursement_date,
        repayment_frequency=loan_type.repayment_frequency
    )

    schedules, loan_details = generate_schedules(
        schedules, pay_days, holiday_count, balance, loan_principal, loan_type, interest_rate, period, 
        expected_first_payment, expected_disbursement_date
    )

    loan_charges = get_loan_charges(loan_type.name, doc.get('branch'))
    loan_details = calculate_loan_charges(schedules, loan_charges, loan_principal, loan_details)

    return schedules, loan_details

def get_loan_document(loan, doc_type):
    fields = [
        'interest_rate', 'principal', 'loan_tenure', 'expected_first_payment', 'expected_disbursement_date',
        'loan_type', 'branch'
    ]
    if doc_type == 'loan':
        fields[0] = 'loan_interest'
    return frappe.db.get_value('Loan Application Plus', loan, fields, as_dict=1)

def get_loan_details(doc, kwargs):
    interest_rate = kwargs.get('interest') or doc.get('loan_interest')
    applied_amount = kwargs.get('principal') or doc.get('principal')
    loan_tenure = kwargs.get('loan_tenure') or doc.get('loan_tenure')
    expected_first_payment = kwargs.get('expected_first_payment') or doc.get('expected_first_payment')
    expected_disbursement_date = kwargs.get('expected_disbursement_date') or doc.get('expected_disbursement_date')
    return interest_rate, applied_amount, loan_tenure, expected_first_payment, expected_disbursement_date

def get_loan_type(loan_type_id):
    return frappe.db.get_value(
        "Loan Product", loan_type_id,
        ["product_name", "repayment_frequency", "repayment_frequency_type", "interest_per", "interest_methodology",
         "grace_on_interest_payment", "amortization_method", "grace_on_interest_charged",
         "loan_transaction_processing_strategy", "name", "grace_on_principal_payment"], as_dict=1)

def calculate_period(loan_tenure, repayment_frequency):
    return int(int(loan_tenure) / int(repayment_frequency))

def generate_schedules(schedules, pay_days, holiday_count, balance, loan_principal, loan_type, interest_rate, period,
                       expected_first_payment, expected_disbursement_date):
    pay_days_count = len(pay_days)
    payment_from_date = expected_disbursement_date
    next_payment_date = expected_first_payment
    total_principal = 0
    total_interest = 0
    temp_interest = 0
    principal_carried = 0

    if loan_type.grace_on_principal_payment > 0 and loan_type.repayment_frequency_type == 'Days':
        period -= (loan_type.grace_on_principal_payment + holiday_count)

    for pay_day in pay_days:
        i = int(pay_day.get('idx'))
        schedule = create_schedule_entry(i, pay_day)
        
        if loan_type.interest_methodology == 'Flat':
            principal = loan_principal / period
            interest = interest_rate * loan_principal
            balance, temp_interest, principal_carried = calculate_repayments(
                balance, i, interest, loan_type, pay_day, period, principal, schedule, temp_interest, principal_carried, pay_days_count)

        elif loan_type.interest_methodology == 'Declining Balance':
            amortized_payment = determine_amortized_payment(interest_rate, loan_principal, period)
            interest = interest_rate * balance
            principal = amortized_payment - interest
            balance, temp_interest, principal_carried = calculate_repayments(
                balance, i, interest, loan_type, pay_day, period, principal, schedule, temp_interest, principal_carried, pay_days_count)

        # payment_from_date = frappe.utils.add_to_date(next_payment_date, days=1)
        # next_payment_date = frappe.utils.add_to_date(next_payment_date, days=int(loan_type.repayment_frequency))
        total_principal += schedule.get('principal')
        total_interest += schedule.get('interest')

        if pay_day.get('is_holiday') == 0:
            schedules.append(schedule)

    loan_details = {
        'total_principal': total_principal,
        'total_interest': total_interest,
        'maturity_date': next_payment_date,
        'total_due': total_principal + total_interest
    }
    
    return schedules, loan_details

def create_schedule_entry(i, pay_day):
    return {
        'installment': i,
        'due_date': pay_day.get('date'),
        'from_date': pay_day.get('from_date'),
        'fees': 0
    }

def get_loan_charges(loan_type_name, branch):
    return frappe.db.sql("""
        SELECT charge.amount, charge.name, charge.charge_name, charge.charge_calculation_type,
               charge.charge_time_type_name
        FROM `tabLoan Charge` as charge
        LEFT JOIN `tabBranch Charge Account` as account on charge.name = account.parent
        LEFT JOIN `tabLoan Product Charge` as product_charge on charge.name = product_charge.charge
        WHERE charge.active = 1 AND product_charge.parent=%(loan_type)s
          AND product_charge.parenttype='Loan Product' AND charge.penalty = 0
          AND charge.charge_time_type_name IN ('Principal due on installment', 'Original Loan Principal', 
            'Percentage of Original Loan Principal per Installment', 'Interest due on installment', 
            'Principal + Interest due on installment', 'Total Outstanding Loan Principal', 'Flat On Installment') 
          AND account.parenttype='Loan Charge' AND account.branch=%(branch)s AND product_charge.branch=%(branch)s
    """, {
        "loan_type": loan_type_name,
        "branch": branch
    }, as_dict=True)

def calculate_loan_charges(schedules, loan_charges, loan_principal, loan_details):
    total_fees = 0
    for charge in loan_charges:
        fees_amount = calculate_fee_amount(charge, loan_principal, loan_details['total_principal'], loan_details['total_interest'])
        for schedule in schedules:
            schedule['fees'] = add_fees_to_schedule(charge, schedule, fees_amount, loan_principal)
            total_fees += schedule['fees']
    loan_details['total_fees'] = total_fees

    for schedule in schedules:
        schedule['total_due'] += schedule['fees']
        loan_details['per_installment_fees'] = schedule['fees']

    loan_details['total_due'] += loan_details['total_fees']
    return loan_details

def calculate_fee_amount(charge, loan_principal, total_principal, total_interest):
    charge_amount = float(charge.amount)
    if charge.charge_time_type_name == 'Flat On Installment':
        return charge_amount
    if charge.charge_time_type_name == 'Principal due on installment':
        return (charge_amount * total_principal) / 100
    if charge.charge_time_type_name == 'Principal + Interest due on installment':
        return (charge_amount * (total_interest + total_principal)) / 100
    if charge.charge_time_type_name == 'Interest due on installment':
        return (charge_amount * total_interest) / 100
    if charge.charge_time_type_name == 'Total Outstanding Loan Principal':
        return (charge_amount * total_principal) / 100
    if charge.charge_time_type_name == 'Percentage of Original Loan Principal per Installment':
        return (charge_amount * loan_principal) / 100
    return 0

def add_fees_to_schedule(charge, schedule, fees_amount, loan_principal):
    charge_amount = float(charge.amount)
    schedule_fees = float(schedule.get('fees', 0))

    if charge.charge_time_type_name == 'Principal due on installment':
        return schedule_fees + ((charge_amount * schedule['principal']) / 100)
    if charge.charge_time_type_name == 'Principal + Interest due on installment':
        return schedule_fees + ((charge_amount * (schedule['interest'] + schedule['principal'])) / 100)
    if charge.charge_time_type_name == 'Interest due on installment':
        return schedule_fees + ((charge_amount * schedule['interest']) / 100)
    if charge.charge_time_type_name == 'Percentage of Original Loan Principal per Installment':
        return schedule_fees + ((charge_amount * loan_principal) / 100)
    if charge.charge_time_type_name == 'Total Outstanding Loan Principal':
        return schedule_fees + ((charge_amount * schedule['principal']) / 100)
    return schedule_fees + fees_amount

def calculate_repayments(balance, i, interest, loan_type, pay_day, period, principal, schedule, temp_interest,
                         principal_carried, pay_days_count):
    if pay_day.get('is_holiday') == 0:
        if loan_type.grace_on_principal_payment >= i:
            schedule['principal'] = 0
            principal = 0
            schedule['interest'] = interest
            schedule['interest_due'] = 0
            temp_interest += interest
            interest = 0
        else:
            schedule['interest'] = interest
            interest += temp_interest
            principal_carried += temp_interest
            schedule['interest_due'] = interest
            if i == pay_days_count:
                schedule['principal'] = balance
                principal = balance
            else:
                principal -= temp_interest
                schedule['principal'] = principal
            temp_interest = 0
    else:
        schedule['interest'] = interest
        schedule['interest_due'] = 0
        schedule['principal'] = 0
        principal = 0
        temp_interest += interest
        interest = 0

        if i == pay_days_count:
            schedule['interest'] = interest
            interest += temp_interest
            schedule['interest_due'] = interest
            schedule['principal'] = balance
            principal = balance

    balance -= principal
    schedule['balance'] = round(balance, 2)
    schedule['total_due'] = interest + principal

    return balance, temp_interest, principal_carried

def determine_amortized_payment(interest_rate, balance, period):
    return (interest_rate * balance * math.pow((1 + interest_rate), period)) / (
            math.pow((1 + interest_rate), period) - 1)
