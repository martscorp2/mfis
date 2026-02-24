import frappe
import datetime
from datetime import datetime, timedelta
import datetime
from datetime import timedelta

def get_repayment_dates_length(start_date_str, grace_period, loan_tenure):
    start_date = datetime.datetime.strptime(start_date_str, "%Y-%m-%d")
    # Assuming grace_period and loan_tenure are in days
    end_date = start_date + timedelta(days=loan_tenure)

    repayment_days = 0
    current_date = start_date

    # Iterate through the date range
    while current_date <= end_date:
        if current_date.weekday() != 6 and current_date.weekday() != 5:  # 6 = Sunday
            repayment_days += 1
        current_date += timedelta(days=1)

    return repayment_days


def to_date_safe(dt):
    if isinstance(dt, datetime.date):
        return dt
    
    return datetime.datetime.strptime(str(dt), "%Y-%m-%d %H:%M:%S").date()

def append_transaction_data(output_list, txn, debit, credit, principal_arreas, interest_arreas, principal_paid, interest_paid,interest_paid2, penalty_paid, days_in_arrears, outstanding_balance, principal_paid2, penalty_paid2):
    output_list.append({
        "posting_date": txn.get("posting_date"),
        "transaction_id": txn.get("transaction_id"),
        "description": txn.get("description"),
        "debit": debit+penalty_paid,
        "credit": credit,
        "principal_arreas": principal_arreas,
        "interest_arreas": interest_arreas,
        "principal_paid": principal_paid,
        "principal_paid2": principal_paid2,
        "interest_paid": interest_paid,
        "interest_paid2": interest_paid2,
        "penalty_paid": penalty_paid,
        "penalty_paid2": penalty_paid2,
        "days_in_arrears": days_in_arrears,
        "outstanding_balance": outstanding_balance
    })


def execute(filters=None):
    if not filters or not filters.get("loan"):
        frappe.throw("Loan filter is required")

    columns = get_columns()
    data, totals = get_data(filters)

    loan_id = filters.loan
    loan_data = frappe.get_doc("Loan Application Plus", loan_id)
    loan_disbursement = frappe.db.get_list("Loan Disbursement", filters={"loan": loan_id}, fields=["disbursement_date", "disbursed_amount"], limit=1)
    loan_interest_expected_ = frappe.db.get_list(
        "Loan Transaction2",
        filters={"loan": loan_id, "transaction_type": 2},
        fields=["amount"],
       
    )
	
	
    if not loan_disbursement:
        frappe.throw("Loan Disbursement record not found for the selected loan.")

    loan_start_date = loan_disbursement[0].disbursement_date
    disbursed_amount = loan_disbursement[0].disbursed_amount
    from mfis.clients import get_daily_interest
    daily_interest = get_daily_interest(loan_id)

    start_date_str  = to_date_safe(loan_start_date)
    grace_period = float(loan_data.grace_period_on_disbursment)
    loan_start_date_dt = loan_start_date
    loan_tenure  = float(loan_data.loan_tenure)
    repayment_days_length = get_repayment_dates_length(str(start_date_str), grace_period, loan_tenure)
    loan_interest_expected = (((loan_data.collection_fees/100)/30)* disbursed_amount* 90) + (((loan_data.collection_fees/100)/30)* disbursed_amount*90)

    data = [row for row in data if row['description'] != "Disbursement"]
    loan_disbursement_row = {
        "posting_date": loan_start_date,
        "transaction_id": "Disbursement",
        "description": "Disbursement",
        "debit": disbursed_amount,
        "credit": 0,
        "principal_arreas": 0,
        "interest_arreas": 0,
        "principal_paid": 0,
        "interest_paid": 0,
        "penalty_paid": 0,
        "penalty_paid2": 0,
        "days_in_arrears": 0,
        "outstanding_balance": disbursed_amount
    }
    data.insert(0, loan_disbursement_row)

    data = [row for row in data if row['description'] != "Apply Interest"]
    running_balance = disbursed_amount + loan_interest_expected
    apply_interest_row = {
        "posting_date": loan_start_date,
        "transaction_id": "Apply Interest",
        "description": "Apply Interest",
        "debit": loan_interest_expected,
        "credit": 0,
        "principal_arreas": 0,
        "interest_arreas": 0,
        "principal_paid": 0,
        "interest_paid": 0,
        "interest_paid2": 0,
        "penalty_paid": 0,
        "penalty_paid2": 0,
        "days_in_arrears": 0,
        "outstanding_balance": running_balance
    }
    data.insert(1, apply_interest_row)

    filtered_data = []
    for i, row in enumerate(data):
        if i < 2:
            filtered_data.append(row)
        elif row['description'] not in ("Disbursement", "Apply Interest"):
            filtered_data.append(row)
    data = filtered_data

    totals_row = {
        "description": "Total",
        "debit": totals["total_debit"],
        "credit": totals["total_credit"],
        "principal_arreas": totals["total_principal_arreas"],
        "interest_arreas": totals["total_interest_arreas"],
        "principal_paid": totals["total_principal_paid"],
        "principal_paid2": totals["total_principal_paid2"],
        "interest_paid": totals["total_interest_paid"],
        "interest_paid2": totals["total_interest_paid2"],
        "penalty_paid": totals["total_penalty_paid"],
        "penalty_paid2": totals["total_penalty_paid2"],
        "days_in_arrears": totals["total_days_in_arrears"],
        "outstanding_balance": totals["last_outstanding_balance"]
    }
    data.append(totals_row)

    return columns, data

def get_columns():
    return [
        {"label": "Transaction No.", "fieldname": "transaction_id", "fieldtype": "Data", "width": 120},
        {"label": "Date", "fieldname": "posting_date", "fieldtype": "datetime", "width": 100},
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
        {"label": "Outstanding Balance", "fieldname": "outstanding_balance", "fieldtype": "Float", "width": 150},
    ]
from datetime import timedelta
import datetime

def get_data(filters=None):
    loan_id = filters.loan
    loan_data = frappe.get_doc("Loan Application Plus", loan_id)
    loan_disbursements = frappe.get_all(
        "Loan Disbursement",
        filters={ "loan": loan_id},
        fields=["*"]
    )
    if loan_disbursements:
        loan_data2 = loan_disbursements[0]  # Get the first matching record
        disbursement_date = loan_data2.get('disbursement_date')


    loan_disbursement = frappe.db.get_list("Loan Disbursement", filters={"loan": loan_id}, fields=["disbursement_date", "disbursed_amount"], limit=1)

    if not loan_disbursement:
        frappe.throw("Loan Disbursement record not found for the selected loan.")
    payment_intervals = loan_data.payment_intervals
    loan_interest_expected_ = frappe.db.get_list(
        "Loan Transaction2",
        filters={"loan": loan_id, "transaction_type": 2},
        fields=["amount"],
       
    )
    loan_interest_expected = loan_interest_expected_[0]["amount"] if loan_interest_expected_ else 0
    grace_period = float(loan_data.grace_period_on_disbursment)
    interestrater = float(loan_data.loan_interest + loan_data.collection_fees)
    loan_start_date = loan_disbursement[0].disbursement_date
    disbursed_amount = loan_disbursement[0].disbursed_amount
    
    loan_start_date_dt = loan_start_date
    
    loan_tenure  = float(loan_data.loan_tenure)
    daily_interest_rate = (interestrater / 100) / 30 if 30 else 0
    penalty_rate = (2.5 / 100) / 30 if 30 else 0
    from mfis.clients import get_daily_interest
    daily_interest = get_daily_interest(loan_id)

 
    # frappe.throw(str(payment_intervals))

    transaction_query = f"""
        SELECT
            transactions.creation AS posting_date,
            transaction_types.description AS description,
            transactions.amount AS amount,
            0 AS credit,
            transactions.principal_repaid_derived + transactions.principal_recovered AS principal,
            transactions.interest_repaid_derived + transactions.interest_recovered AS interest,
            transactions.penalties_repaid_derived + transactions.penalties_recovered AS penalty,
            transactions.name AS transaction_id,
            transactions.description AS org_desc
        FROM `tabLoan Transaction2` AS transactions
        JOIN `tabLoan Transaction Type` AS transaction_types ON transactions.transaction_type = transaction_types.name
        WHERE transactions.loan = '{loan_id}'
            AND transaction_types.description NOT IN ('Apply Interest')
            #  

        UNION ALL

        SELECT
            repayment.created_on AS posting_date,
            'Loan Repayment' AS description,
            repayment.amount AS amount,
            repayment.amount AS credit,
            0 AS principal,
            0 AS interest,
            0 AS penalty,
            repayment.name AS transaction_id,
            '' AS org_desc
        FROM `tabLoan Repayment` AS repayment
        WHERE  repayment.loan = '{loan_id}' and flagged = 0

        UNION ALL

        SELECT
            waive.creation AS posting_date,
            CONCAT('Waive Loan II-', waive.waive_type) AS description,
            waive.amount AS amount,
            waive.amount AS credit,
            0 AS principal,
            0 AS interest,
            0 AS penalty,
            waive.name AS transaction_id,
            '' AS org_desc
        FROM `tabWaive Loan II` AS waive
        WHERE waive.loan = '{loan_id}'

        UNION ALL

        SELECT
            writeoff.creation AS posting_date,
            CONCAT('Write off II-', writeoff.waive_type) AS description,
            writeoff.amount AS amount,
            writeoff.amount AS credit,
            0 AS principal,
            0 AS interest,
            0 AS penalty,
            writeoff.name AS transaction_id,
            '' AS org_desc
        FROM `tabWrite Off Loan II` AS writeoff
        WHERE writeoff.loan = '{loan_id}'

        ORDER BY posting_date asc
    """

    existing_transactions = frappe.db.sql(transaction_query, as_dict=True)

    running_principal_balance = disbursed_amount + loan_interest_expected
    unpaid_interest_arreas = 0
    unpaid_penalty_arreas = 0
    principal_arreas = 0
    last_posted_date = None
    today_interest = 0
    days_in_arrears = 0
    total_debit = disbursed_amount + loan_interest_expected

    totals = {
        "total_credit": 0,
        "total_principal_paid": 0,
        "total_principal_paid2": 0,
        "total_interest_paid": 0,
        "total_interest_paid2": 0,
        "total_penalty_paid": 0,
        "total_unpaid_interest_arreas": 0,
        "total_unpaid_penalty_arreas": 0,
        "total_today_interest": 0,
        "total_principal_arreas": 0,
        "total_days_in_arrears": 0,
        "total_penalty_paid2": 0,
        "last_outstanding_balance": running_principal_balance + loan_interest_expected,
        "total_debit": total_debit,
        "total_interest_arreas": 0, 
    }

    output = []
    initial_outstanding_balance = running_principal_balance + loan_interest_expected
    interest_arreas = 0  # Initialize interest_arreas here
    totaldailpaid = 0
    lastpaidpriciple = 0
    lastpaidpriciple2 = 0
    penalty_paid = 0
    interest_paid2b = 0
    trrr = 0
    all_dates = []  # Initialize the array to store all dates

    for txn in existing_transactions:
        amount = txn.get("amount", 0.0)
        txn_date = txn.get("posting_date")
        if txn_date:
            all_dates.append(txn_date)  # Add the date to the array

    for txn in existing_transactions:
        amount = txn.get("amount", 0.0)
        
        penalty_paid2 = 0
        principal_paid = 0
        principal_paid2 = 0
        interest_paid = 0
        interest_paid2 = 0
        interest_paid_arrears = 0
        credit = 0
        debit = 0
        original_description = txn.get("org_desc","")
        import calendar
        start_date_str  = to_date_safe(loan_start_date)
        repayment_days_length = get_repayment_dates_length(str(start_date_str), grace_period, loan_tenure)
        try:
            current_date = txn["posting_date"].date() if isinstance(txn["posting_date"], datetime.datetime) else txn["posting_date"]
        except Exception as e:
            frappe.log_error(f"Error processing posting_date: {e}", "Loan Statement-W")
            current_date = None

		
        daily_interest2 = disbursed_amount * ((interestrater / 100) / 30)

        grace_period_interest = grace_period * daily_interest
        total_interest = ((loan_tenure - grace_period) * daily_interest) + grace_period_interest

        txn_date = txn.get("posting_date")  # ensure txn["date"] is a datetime.date or string
        if isinstance(txn_date, str):
            txn_date = datetime.strptime(txn_date, "%Y-%m-%d").date()
        from datetime import date

        if not txn_date:
            txn_date = date.today()

        # frappe.throw(str(txn_date))
        year = txn_date.year
        month = txn_date.month
        days_in_month = calendar.monthrange(year, month)[1]

        amount = txn.get("amount", 0.0)
        daily_interest = daily_interest2 * days_in_month
        intereser_ =  (daily_interest2*30) * loan_tenure

        last_posted_date = current_date
        try:
            today = datetime.datetime.today()     
        except Exception as e:
            frappe.log_error(f"Error processing posting_date: {e}", "Loan Statement-W")
            today = None
 
        constant_due_amount = (disbursed_amount + intereser_) / ((repayment_days_length+2))
        daily_interest_p = round((constant_due_amount-daily_interest),2)
        # frappe.throw(str(daily_interest_p))
        grace_period_days = grace_period
        if payment_intervals == "Weeks":
            grace_period_days=7
            grace_period = 7
        elif payment_intervals == "Months":
            grace_period_days=30
            grace_period = 30

        # grace_period_end_date = loan_start_date + timedelta(days=grace_period_days)
        # if grace_period == 0 or current_date >= to_date_safe(grace_period_end_date):
        #     if totaldailpaid < daily_interest:
        #         today_interest = daily_interest
               
        #     else:
        #         today_interest = 0
        #     if last_posted_date is not None and current_date > last_posted_date:
        #         days_since_last = (current_date - last_posted_date).days
        #         today_interest += running_principal_balance * daily_interest_rate * days_since_last
        #         if principal_arreas > 0:
        #             days_in_arrears = days_since_last
        #     elif last_posted_date is None and current_date > loan_start_date_dt:
        #         days_since_last = (current_date - loan_start_date_dt).days
        #         today_interest += running_principal_balance * daily_interest_rate * days_since_last
        #         if principal_arreas > 0:
        #             days_in_arrears = days_since_last

        #     last_posted_date = current_date

        # if today.weekday() == 1:
        #     daily_interest = (daily_interest*3)
        # isskippale = 0
        # if today.weekday() == 5 or today.weekday() == 6:
        #     isskippale = 1

        if txn["description"] not in ("Disburserment"):
            if txn["description"] in ("Arreas"):
                trrr = 1
                interest_arreas += daily_interest
                principal_arreas += daily_interest_p
                unpaid_penalty_arreas += ((0.25/100)/30) * daily_interest_p
                penalty_paid = unpaid_penalty_arreas

                import datetime
                count = 0
                check_date_str = txn.get("posting_date")

                if isinstance(check_date_str, str):
                    check_date = datetime.datetime.strptime(check_date_str, "%Y-%m-%d %H:%M:%S").date()
                else:
                    check_date = check_date_str

                check_date += datetime.timedelta(days=1)

                while check_date not in all_dates:
                    if all_dates and check_date > all_dates[-1]:
                        break

                    txn["posting_date"] = check_date.strftime("%Y-%m-%d %H:%M:%S")
                    principal_arreas += daily_interest_p
                    unpaid_penalty_arreas += ((0.25/100)/30) * daily_interest_p
                    append_transaction_data(
                    output, txn, debit, credit, 0, interest_arreas, principal_paid,
                    interest_paid, interest_paid2, penalty_paid, days_in_arrears,
                    running_principal_balance, principal_paid2, penalty_paid2
                    )
                    count += 1
                    check_date += datetime.timedelta(days=1)

                trrr = 0


            elif txn["description"] in ("Penalty"):
                unpaid_penalty_arreas += amount
                debit = amount
            elif txn["description"] in ("Loan Repayment",):
                credit = amount
                running_principal_balance -= credit
                payment_allocation = credit
                penalty_paid = 0

                    # 1. Pay Interest Arrears
                if payment_allocation > 0 and interest_arreas <= payment_allocation:
                    interest_paid_arrears = min(payment_allocation, unpaid_interest_arreas)
                    interest_paid_arrears = payment_allocation  # Pay whatever is left in payment_allocation
                    unpaid_interest_arreas -= interest_paid_arrears
                    if unpaid_interest_arreas < 0:
                        unpaid_interest_arreas = 0  # Prevent negative values
                    
                    payment_allocation -= interest_arreas
                    interest_paid += interest_arreas
                    interest_arreas -= interest_arreas
                    if interest_arreas < 0:
                        interest_arreas = 0  
                else:
                    # If payment_allocation is less than interest_arreas, pay the remaining amount in interest arrears
                    interest_paid_arrears = payment_allocation  # Pay whatever is left in payment_allocation
                    unpaid_interest_arreas -= interest_paid_arrears
                    if unpaid_interest_arreas < 0:
                        unpaid_interest_arreas = 0  # Prevent negative values
                    
                    payment_allocation -= interest_paid_arrears
                    interest_paid += interest_paid_arrears
                    interest_arreas -= interest_paid_arrears
                    if interest_arreas < 0:
                        interest_arreas = 0  # Prevent negative values


                # 2. Pay Penalty Arrears
                if payment_allocation > 0 and unpaid_penalty_arreas <= payment_allocation:
                    penalty_paid2 = min(payment_allocation, unpaid_penalty_arreas)
                    unpaid_penalty_arreas -= penalty_paid2
                    payment_allocation -= penalty_paid2
                else:
                    penalty_paid2 = payment_allocation  # Pay whatever is left in payment_allocation
                    unpaid_penalty_arreas -= penalty_paid2
                    payment_allocation -= penalty_paid2
               

                # 4. Pay Principal Arrears
                if payment_allocation > 0 and principal_arreas <= payment_allocation:
                    principal_paid_arrears = min(payment_allocation, principal_arreas)
                    principal_arreas -= principal_paid_arrears
                    principal_paid2 += principal_paid_arrears
                    payment_allocation -= principal_paid_arrears
                else:
                    principal_paid_arrears = payment_allocation  # Pay whatever is left in payment_allocation
                    principal_arreas -= principal_paid_arrears
                    principal_paid2 += principal_paid_arrears
                    payment_allocation -= principal_paid_arrears

                    # 5. Pay Current Principal
                if payment_allocation >= daily_interest_p:
                    principal_paid_current = payment_allocation
                    principal_paid += principal_paid_current
                    payment_allocation -= principal_paid_current
                    running_principal_balance -= principal_paid_current
                else:
                    principal_paid_current = payment_allocation
                    principal_arreas  += (daily_interest_p - principal_paid_current)
                    principal_paid += principal_paid_current
                    payment_allocation = 0
                    running_principal_balance -= principal_paid_current

            elif txn["description"] in ( "Write off II-Principle", "Savings To Loan Transfer"):
                credit = amount
                payment_allocation = credit
                daily_interest_p -= principal_paid
                # 1. Pay interest in Arrears first
                interest_paid_arrears = min(payment_allocation, unpaid_interest_arreas)
                payment_allocation -= interest_paid_arrears
                unpaid_interest_arreas -= interest_paid_arrears
                interest_paid += interest_paid_arrears

                # 2. Pay penalties second
                penalty_paid = min(payment_allocation, unpaid_penalty_arreas)
                payment_allocation -= penalty_paid
                unpaid_penalty_arreas -= penalty_paid

                # 3. Pay today interest
                interest_paid_today = min(payment_allocation, today_interest)
                payment_allocation -= interest_paid_today
                today_interest -= interest_paid_today
                interest_paid += interest_paid_today

                # 4. Clear Principle in arrears
                principal_paid_arrears = min(payment_allocation, principal_arreas)
                payment_allocation -= principal_paid_arrears
                principal_arreas -= principal_paid_arrears
                principal_paid += principal_paid_arrears

                # 5. Use All remaining money to pay Principle
                if interest_paid2 > daily_interest:
                    principal_paid += payment_allocation
                    running_principal_balance -= payment_allocation
            elif txn["description"]  in ("Loan Closure"):
                amount = running_principal_balance
                debit = amount
                running_principal_balance -= credit
                payment_allocation = credit
                penalty_paid = 0

                # 4. Pay Principal Arrears
                if payment_allocation > 0 and principal_arreas <= payment_allocation:
                    principal_paid_arrears = min(payment_allocation, principal_arreas)
                    principal_arreas -= principal_paid_arrears
                    principal_paid2 += principal_paid_arrears
                    payment_allocation -= principal_paid_arrears
                else:
                    principal_paid_arrears = payment_allocation  # Pay whatever is left in payment_allocation
                    principal_arreas -= principal_paid_arrears
                    principal_paid2 += principal_paid_arrears
                    payment_allocation -= principal_paid_arrears

                    # 1. Pay Interest Arrears
                if payment_allocation > 0 and interest_arreas <= payment_allocation:
                    interest_paid_arrears = min(payment_allocation, unpaid_interest_arreas)
                    interest_paid_arrears = payment_allocation  # Pay whatever is left in payment_allocation
                    unpaid_interest_arreas -= interest_paid_arrears
                    if unpaid_interest_arreas < 0:
                        unpaid_interest_arreas = 0  # Prevent negative values
                    
                    payment_allocation -= interest_arreas
                    interest_paid += interest_arreas
                    interest_arreas -= interest_arreas
                    if interest_arreas < 0:
                        interest_arreas = 0  
                else:
                    # If payment_allocation is less than interest_arreas, pay the remaining amount in interest arrears
                    interest_paid_arrears = payment_allocation  # Pay whatever is left in payment_allocation
                    unpaid_interest_arreas -= interest_paid_arrears
                    if unpaid_interest_arreas < 0:
                        unpaid_interest_arreas = 0  # Prevent negative values
                    
                    payment_allocation -= interest_paid_arrears
                    interest_paid += interest_paid_arrears
                    interest_arreas -= interest_paid_arrears
                    if interest_arreas < 0:
                        interest_arreas = 0  # Prevent negative values


                # 2. Pay Penalty Arrears
                if payment_allocation > 0 and unpaid_penalty_arreas <= payment_allocation:
                    penalty_paid2 = min(payment_allocation, unpaid_penalty_arreas)
                    unpaid_penalty_arreas -= penalty_paid2
                    payment_allocation -= penalty_paid2
                else:
                    penalty_paid2 = payment_allocation  # Pay whatever is left in payment_allocation
                    unpaid_penalty_arreas -= penalty_paid2
                    payment_allocation -= penalty_paid2
               

                    # 5. Pay Current Principal
                if payment_allocation >= daily_interest_p:
                    principal_paid_current = payment_allocation
                    principal_paid += principal_paid_current
                    payment_allocation -= principal_paid_current
                    running_principal_balance -= principal_paid_current
                else:
                    principal_paid_current = payment_allocation
                    principal_arreas  += (daily_interest_p - principal_paid_current)
                    principal_paid += principal_paid_current
                    payment_allocation = 0
                    running_principal_balance -= principal_paid_current
            elif txn["description"] not in ("Disbursement"):
                debit = amount # Handle other debit transactions
            if txn["description"] not in ("Loan Repayment"):
                append_transaction_data(
                output, txn, debit, credit, principal_arreas, interest_arreas, principal_paid, interest_paid, interest_paid2, penalty_paid, days_in_arrears,
                running_principal_balance, principal_paid2, penalty_paid2
                )
            else:
                append_transaction_data(
                output, txn, debit, credit, 0, interest_arreas, principal_paid, interest_paid, interest_paid2, penalty_paid, days_in_arrears,
                running_principal_balance, principal_paid2, penalty_paid2
                )



            lastpaidpriciple = principal_paid
            lastpaidpriciple2 = interest_paid2
            if interest_paid2 > daily_interest:
                localalace  =constant_due_amount-principal_paid
                principal_arreas += localalace
                if localalace >= 0:
                    penalty_paid  += (2.5/100)/30*((localalace))
            totals["total_credit"] += credit
            totals["total_principal_paid"] += principal_paid
            totals["total_principal_paid2"] += principal_paid2
            totals["total_interest_paid"] += interest_paid
            totals["total_interest_paid2"] += interest_paid2 
            totals["total_penalty_paid"] += penalty_paid
            totals["total_unpaid_interest_arreas"] += unpaid_interest_arreas
            totals["total_unpaid_penalty_arreas"] += unpaid_penalty_arreas
            totals["total_today_interest"] = today_interest
            totals["total_principal_arreas"] += principal_arreas
            totals["total_penalty_paid2"] += penalty_paid2
            totals["total_days_in_arrears"] += days_in_arrears
            totals["last_outstanding_balance"] = running_principal_balance 
            totals["total_debit"] += debit
            totals["total_interest_arreas"] += interest_arreas

    return output, totals
