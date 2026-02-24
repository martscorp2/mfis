import frappe
from datetime import date, timedelta

def get_days(start_date, loan_term, loan_term_type='Days', disbursement_date=None, repayment_frequency=1):
    public_holidays = frappe.get_list("Holiday",
                                      filters={
                                          'is_active': '1',
                                          'date': ['>', start_date]
                                      },
                                      fields=['date'],
                                      order_by='date asc')

    public_holidays_to_use = [frappe.utils.getdate(day.date) for day in public_holidays]

    pay_days = []
    holiday_count = 0

    if disbursement_date is None:
        disbursement_date = start_date

    return generate_days(frappe.utils.getdate(disbursement_date), holiday_count, loan_term, loan_term_type, pay_days,
                         public_holidays_to_use, repayment_frequency, frappe.utils.getdate(start_date))


def generate_days(disbursement_date, holiday_count, loan_term, loan_term_type, pay_days, public_holidays_to_use,
                  repayment_frequency, start_date):

    days = 0
    current_date = frappe.utils.getdate(start_date)
    from_date = frappe.utils.getdate(disbursement_date)

    while days < int(loan_term):
        days += 1
        pay_day = {
            'date': current_date,
            'idx': days,
            'from_date': from_date
        }

        if current_date.isoweekday() != 7:
            if current_date not in public_holidays_to_use:
                pay_day['is_holiday'] = 0
            else:
                pay_day['is_holiday'] = 1
                holiday_count += 1
        else:
            pay_day['is_holiday'] = 1
            holiday_count += 1
            if days == int(loan_term):
                pay_day['is_holiday'] = 0

        pay_days.append(pay_day)

        from_date += timedelta(days=1)

        if loan_term_type == 'Weeks':
            days_to_add = 7 // int(repayment_frequency)
        elif loan_term_type == 'Days':
            days_to_add = 1
        elif loan_term_type == 'Months':
            days_to_add = 30 // int(repayment_frequency)

        current_date += timedelta(days=days_to_add)

    return pay_days, holiday_count
