import frappe 
from datetime import datetime, timedelta
from datetime import date
from datetime import datetime, timedelta, time

def append_transaction_data(output_list, txn, repayment_amount, balances, daily_interest=0):
    remaining = repayment_amount


    # Pay Penalty Arrears
    penalty_paid = 0
    if balances['penalty_arrears'] > 0 and remaining > 0:
        if remaining >= balances['penalty_arrears']:
            penalty_paid = balances['penalty_arrears']
            remaining -= balances['penalty_arrears']
            balances['penalty_arrears'] = 0
        else:
            penalty_paid = remaining
            balances['penalty_arrears'] -= remaining
            remaining = 0

    # Pay Interest Arrears
    interest_paid_arrears = 0
    if balances['interest_arrears'] > 0 and remaining > 0:
        if remaining >= balances['interest_arrears']:
            interest_paid_arrears = balances['interest_arrears']
            remaining -= balances['interest_arrears']
            balances['interest_arrears'] = 0
        else:
            interest_paid_arrears = remaining
            balances['interest_arrears'] -= remaining
            remaining = 0
    interest_paid_amount = interest_paid_arrears



    interest_paid_current = 0
    if balances['current_interest'] > 0 and remaining > 0:
        current_interest_due = balances['current_interest']
  
        if remaining >= current_interest_due:
            interest_paid_current = current_interest_due
            remaining -= current_interest_due
            balances['interest_paid_current'] = current_interest_due
            balances['current_interest'] = max(balances['current_interest'] - current_interest_due, 0)
        else:
            interest_paid_current = remaining
            balances['current_interest'] -= remaining
            remaining = 0
            balances['interest_paid_current'] = remaining

    # Pay Principal Arrears
    principal_paid_arrears = 0
    if balances['principal_arrears'] > 0 and remaining > 0:
        if remaining >= balances['principal_arrears']:
            principal_paid_arrears = balances['principal_arrears']
            remaining -= balances['principal_arrears']
            balances['principal_arrears'] = 0
        else:
            principal_paid_arrears = remaining
            balances['principal_arrears'] -= remaining
            remaining = 0
    # Pay Current Principal
    principal_paid_current = 0
    if remaining>0:
        principal_paid_current = remaining

    # Calculate outstanding balance
    outstanding_balance = txn.get('outstanding_balance', 0) - repayment_amount + remaining
    # Append transaction row
    output_list.append({
        'transaction_id': txn.get('transaction_id'),
        'posting_date': txn.get('posting_date'),
        'description': txn.get('description'),
        'debit': txn.get('debit', 0),
        'credit': repayment_amount,
        'principal_arreas': balances['principal_arrears'] ,
        'interest_arreas': balances['interest_arrears'] ,
        'principal_paid2': principal_paid_arrears,
        'interest_paid': interest_paid_amount,
        'penalty_paid': balances['penalty_arrears'],
        'penalty_paidbl': balances['penalty_arrears'] ,
        'days_in_arrears': 0,
        'principal_paid': principal_paid_current,
        'interest_paid2': interest_paid_current,
        'penalty_paid2': penalty_paid,
        'ppw': txn.get('ppw', 0),
        'ppw2': txn.get('ppw2', 0),
        'ppw3': txn.get('ppw3', 0),
        'ppw4': txn.get('ppw4', 0),
        'ppw5': txn.get('ppw5', 0),
        'outstanding_balance': outstanding_balance
    })

def append_transaction_data2(output_list, txn):
    output_list.append({
        "posting_date": txn.get("posting_date"),
        "transaction_id": txn.get("transaction_id"),
        "description": txn.get("description"),
        "debit": txn.get("debit", 0),
        "credit": txn.get("credit", 0),
        "principal_arreas": 0, "interest_arreas": 0, "principal_paid2": 0,
        "interest_paid": 0, "penalty_paid": 0, "penalty_paidbl": 0,
        "days_in_arrears": 0, "principal_paid": 0, "interest_paid2": 0,
        "penalty_paid2": 0, "ppw": 0, "ppw2": 0, "ppw3": 0, "ppw4": 0,
        "ppw5": 0, "outstanding_balance": txn.get("debit", 0) - txn.get("credit", 0)
    })

def append_transaction_data3(text,output_list, posting_date, arrears_days, amm, amm2, amm3):
    output_list.append({
        "posting_date": posting_date,
        "transaction_id": f"System-{posting_date.strftime('%Y%m%d')}",
        "description": text,
        "debit": amm3,
        "credit": 0, 
        "principal_arreas": amm2, "interest_arreas": amm, "principal_paid2": 0,
        "interest_paid": 0, "penalty_paid": amm3, "penalty_paidbl": 0,
        "days_in_arrears": arrears_days, "principal_paid": 0, "interest_paid2": 0,
        "penalty_paid2": 0, "ppw": 0, "ppw2": 0, "ppw3": 0, "ppw4": 0,
        "ppw5": 0, "outstanding_balance": 0
    })

def append_transaction_data4(txt, output_list, posting_date, arrears_days, grace_period_interest):
    output_list.append({
        "posting_date": posting_date + timedelta(days=1),
        "transaction_id": f"{posting_date.strftime('%Y%m%d')}",
        "description": txt,
        "debit": 0,
        "credit": 0,
        "principal_arreas": 0, "interest_arreas": grace_period_interest, "principal_paid2": 0,
        "interest_paid": 0, "penalty_paid": 0, "penalty_paidbl": 0,
        "days_in_arrears": arrears_days, "principal_paid": 0, "interest_paid2": 0,
        "penalty_paid2": 0, "ppw": 0, "ppw2": 0, "ppw3": 0, "ppw4": 0,
        "ppw5": 0, "outstanding_balance": 0
    })

@frappe.whitelist()
def execute(filters=None):
    if not filters or not filters.get("loan"):
        frappe.throw("Loan filter is required")

    columns = get_columns()
    data, totals = get_data(filters)

    totals_row = {
        "transaction_id": "Total", "posting_date": "", "description": "Total",
        "debit": totals["total_debit"], "credit": totals["total_credit"],
        "principal_arreas": 0, "interest_arreas": 0, "principal_paid2": 0,
        "interest_paid": 0, "penalty_paid": 0, "penalty_paidbl": 0,
        "days_in_arrears": 0, "principal_paid": 0, "interest_paid2": 0,
        "penalty_paid2": 0, "ppw": 0, "ppw2": 0, "ppw3": 0, "ppw4": 0,
        "ppw5": 0, "outstanding_balance": totals["total_debit"] - totals["total_credit"]
    }
    data.append(totals_row)
    return columns, data

def get_columns():
    return [
        {"label": "Transaction No.", "fieldname": "transaction_id", "fieldtype": "Data", "width": 120},
        {"label": "Date", "fieldname": "posting_date", "fieldtype": "Datetime", "width": 100},
        {"label": "Description", "fieldname": "description", "fieldtype": "Data", "width": 160},
        {"label": "Dr", "fieldname": "debit", "fieldtype": "Float", "width": 100},
        {"label": "Cr.", "fieldname": "credit", "fieldtype": "Float", "width": 100},
        {"label": "Arr. Principle", "fieldname": "principal_arreas", "fieldtype": "Float", "width": 130},
        {"label": "Arr. Interest", "fieldname": "interest_arreas", "fieldtype": "Float", "width": 130},
        {"label": "Arr. Principle Pay", "fieldname": "principal_paid2", "fieldtype": "Float", "width": 130},
        {"label": "Arr. Interest Pay", "fieldname": "interest_paid", "fieldtype": "Float", "width": 130},
        {"label": "Penalty Calculation", "fieldname": "penalty_paid", "fieldtype": "Float", "width": 130},
        {"label": "Penalty Balance", "fieldname": "penalty_paidbl", "fieldtype": "Float", "width": 130},
        {"label": "Days In Arrears", "fieldname": "days_in_arrears", "fieldtype": "Float", "width": 130},
        {"label": "Payment Principle", "fieldname": "principal_paid", "fieldtype": "Float", "width": 130},
        {"label": "Payment Interest", "fieldname": "interest_paid2", "fieldtype": "Float", "width": 130},
        {"label": "Payment Penalty", "fieldname": "penalty_paid2", "fieldtype": "Float", "width": 130},
        {"label": "Principle Written off", "fieldname": "ppw", "fieldtype": "Float", "width": 130},
        {"label": "Interest Written off", "fieldname": "ppw2", "fieldtype": "Float", "width": 130},
        {"label": "Penalties  Written off", "fieldname": "ppw3", "fieldtype": "Float", "width": 130},
        {"label": "Interest Waived", "fieldname": "ppw4", "fieldtype": "Float", "width": 130},
        {"label": "Penalties  Waived", "fieldname": "ppw5", "fieldtype": "Float", "width": 130},
        {"label": "Outstanding Balance", "fieldname": "outstanding_balance", "fieldtype": "Float", "width": 150},
    ]
import frappe
from datetime import datetime, timedelta

def get_data(filters=None):
    processed_transactions = []  
    loan_id = filters.loan
    loan = frappe.get_doc("Loan Application Plus", loan_id)
    lopped = 0
    loan_tenure = int(loan.loan_tenure or 0)
    try:
        payment_interval = int(loan.payment_intervals)
    except (ValueError, TypeError):
        payment_interval = 1

    grace_period = int(loan.grace_period_on_disbursment or 0) - 1

    # --- Get Loan Disbursement ---
    disb = frappe.db.get_list(
        "Loan Disbursement",
        filters={"loan": loan_id},
        fields=["disbursement_date", "disbursed_amount"],
        limit=1
    )
    if not disb:
        frappe.throw("Loan Disbursement not found.")

    disbursement_date = disb[0].disbursement_date
    if isinstance(disbursement_date, str):
        disbursement_date = datetime.strptime(disbursement_date.split(" ")[0], "%Y-%m-%d").date()
    elif isinstance(disbursement_date, datetime):
        disbursement_date = disbursement_date.date()

    disbursed_amount = disb[0].disbursed_amount

    # --- Compute interest ---
    interest_rate_per_day = ((loan.loan_interest +loan.collection_fees )/ 100) / 30
    daily_interest = disbursed_amount * interest_rate_per_day
    daily_interest2 = disbursed_amount * interest_rate_per_day

    actual_repayment_days = loan_tenure - grace_period
    grace_period_interest = 0
    for i in range((grace_period+1)):
        grace_period_interest += daily_interest

    total_interest = (loan_tenure *  daily_interest)

    repayment_dates = []
    current_date = disbursement_date + timedelta(days=grace_period)
    end_date = current_date + timedelta(days=loan_tenure)

    while current_date <= end_date:
        if current_date.weekday() != 6:
            repayment_dates.append(current_date)
        current_date += timedelta(days=payment_interval)

    if not repayment_dates:
        frappe.throw("No repayment dates found (possibly all Sundays).")

    constant_due_amount = (disbursed_amount + total_interest) / (len(repayment_dates)-(grace_period+1))
    # frappe.throw(str(constant_due_amount))
   
    daily_principle = constant_due_amount-daily_interest

    output = []
    append_transaction_data2(output, {
        "posting_date": disbursement_date,
        "transaction_id": "Disbursement",
        "description": "Disbursement",
        "debit": disbursed_amount,
        "credit": 0
    })

    # --- Apply interest transaction ---
    loan_interest_expected = frappe.db.get_list(
        "Loan Transaction2", filters={"loan": loan_id, "transaction_type": 2}, fields=["amount"]
    )
    interest_amount = total_interest
    append_transaction_data2(output, {
        "posting_date": disbursement_date,
        "transaction_id": "Apply Interest",
        "description": "Apply Interest",
        "debit": interest_amount,
        "credit": 0
    })

    total_debit = disbursed_amount + interest_amount
    total_credit = 0

    # --- Process repayments ---
    repayments = frappe.db.get_list(
        "Loan Repayment",
        filters={"loan": loan_id, "flagged": 0},
        fields=["creation", "amount", "name"]
    )
   
    sorted_repayments = sorted(repayments, key=lambda x: x['creation'])

    expected_days = []
    current_day = disbursement_date + timedelta(days=grace_period)
    current_day2 = disbursement_date + timedelta(days=grace_period)
    current_day3 = disbursement_date + timedelta(days=grace_period+1)
    # frappe.throw(str(current_day2))

    for _ in range(loan_tenure - 6):
        if current_day.weekday() != 6:
            expected_days.append(current_day)
        current_day += timedelta(days=payment_interval)

    last_posted_day = current_day2
    repayment_dates_set = set()
  
    interest_arrears_outstanding = 0
    balances = {"penalty_arrears": 0, "interest_arrears": 0, "principal_arrears": 0, "current_interest": 0, "current_principal": 0}
    lastestdater  = disbursement_date

    for txn in sorted_repayments:

        txn_date = txn['creation']
        if txn_date.weekday() == 0:
            daily_interest= daily_interest2*2
        else:
            daily_interest = daily_interest2

        if isinstance(txn_date, str):
            txn_date = datetime.strptime(txn_date.split(" ")[0], "%Y-%m-%d %H:%M:%S").date()
        elif isinstance(txn_date, datetime):
            txn_date = txn_date.date()

        day = last_posted_day + timedelta(days=1)

        if day.weekday() == 0:
            daily_interest= daily_interest2*2
        else:
            daily_interest = daily_interest2
        # if str(day) == "2025-03-01":
        #     frappe.throw(f"{day} — {day.strftime('%A')} — {daily_interest}")

        # frappe.throw(str(txn_date)+"--"+str(current_day2))
        if txn_date > current_day3 :
 
           
            if txn_date.weekday() == 0:
                daily_interest= daily_interest2*2
            else:
                daily_interest = daily_interest2

            existing=next((p for p in processed_transactions if p['date']==txn_date),None)
            if existing:
                repayment_amount=int(float(daily_interest))-int(float(existing.get("amount",0)))
                balances['current_interest']=repayment_amount
             

                append_transaction_data(output,{"posting_date":txn_date,"transaction_id":txn['name'],"description":"Loan Repayment","debit":0},txn['amount'],balances,daily_interest=repayment_amount)
            else:
  
                if txn_date > current_day2 and lopped == 0:
                   
                    trate = current_day2 - timedelta(days=1)
                    trate = datetime.combine(trate, time(23, 0, 0))  
                    balances['interest_arrears']+=grace_period_interest
                    append_transaction_data4("Arreas-Grace", output, trate, 1,grace_period_interest)
                    lopped = 1
                    total_credit += txn['amount']
                    last_posted_day = txn_date
                    repayment_dates_set.add(txn_date)
                repayment_amount=int(float(daily_interest))
                balances['current_interest']=repayment_amount

                if txn_date > current_day3 :
                    
                    while day < txn_date:
                        if day.weekday() == 0:
                            daily_interest= daily_interest2*2
                        else:
                            daily_interest = daily_interest2
                            
                        if day.weekday() != 6 and day in expected_days:

                            ttintereets = daily_interest
                            if balances['interest_arrears'] == grace_period_interest:
                                ttintereets = daily_interest+balances['interest_arrears']

                            balances['interest_arrears'] += daily_interest
                            balances['principal_arrears'] += (constant_due_amount- ttintereets)
                            balances['penalty_arrears']= ((1.25/100)/30)*balances['principal_arrears']

                            append_transaction_data3("Arreas-Skipped", output, day, 1, balances['interest_arrears'], balances['principal_arrears'], balances['penalty_arrears'])
                        day += timedelta(days=1)
                append_transaction_data(output,{"posting_date":txn_date,"transaction_id":txn['name'],"description":"Loan Repayment","debit":0},txn['amount'],balances,daily_interest=repayment_amount)
                processed_transactions.append({"date":txn_date,"amount":balances.get('interest_paid_current',0)})
        else:
                
                repayment_amount=0
                balances['current_interest']=repayment_amount
                append_transaction_data(output,{"posting_date":txn_date,"transaction_id":txn['name'],"description":"Loan Repayment-G","debit":0},txn['amount'],balances,daily_interest=repayment_amount)


    if txn_date > current_day3 :
        last_posted_day2 = last_posted_day
        loaderx = 0
        for day in expected_days:
            if day > current_day3 and lopped == 0:

                trate = current_day2 - timedelta(days=1)
                trate = datetime.combine(trate, time(23, 0, 0))  # adds 23:00:00 time
                balances['interest_arrears'] += grace_period_interest
                append_transaction_data4("Arreas-Grace-2",output, trate, 1, grace_period_interest)
                lopped = 1
                last_posted_day2 = trate  # okay here — set once when grace processed
                repayment_dates_set.add(trate)
            
                continue  # skip to next iteration

            # now properly check skipped days after the grace period
            if day > last_posted_day2 and day < date.today():
                if day.weekday() == 0:
                    daily_interest = daily_interest2 * 2
                else:
                    daily_interest = daily_interest2

                ttintereets = daily_interest
                if balances['interest_arrears'] == grace_period_interest:
                    ttintereets = daily_interest+balances['interest_arrears']



                balances['interest_arrears'] += daily_interest
                balances['principal_arrears'] += (constant_due_amount- ttintereets)
                balances['penalty_arrears']= ((1.25/100)/30)*balances['principal_arrears']
                append_transaction_data3("Arrears-Skipped-2", output, day, 1,  balances['interest_arrears'],
                                        balances['principal_arrears'], balances['penalty_arrears'])

                # 👇 important: advance last_posted_day2 to current day
                last_posted_day2 = day

    totals = {"total_debit": total_debit, "total_credit": total_credit}
    return output, totals
