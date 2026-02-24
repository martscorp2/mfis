import frappe
import datetime
from datetime import datetime, timedelta
import datetime
from datetime import timedelta
from frappe.utils import getdate

def get_repayment_dates_length(start_date_str, grace_period, loan_tenure, data_skipped):
    start_date = datetime.datetime.strptime(start_date_str, "%Y-%m-%d")
    # Assuming grace_period and loan_tenure are in days
    end_date = start_date + timedelta(days=loan_tenure)

    repayment_days = 0
    current_date = start_date

    # Iterate through the date range
    while current_date <= end_date:
        if current_date.weekday() not in data_skipped:  # 6 = Sunday
            repayment_days += 1
        current_date += timedelta(days=1)

    return (repayment_days-grace_period)
def get_skipped_days(loan_application):
    skipped_days = []    # e.g., ['Sunday', 'Saturday']
    skipped_dates = []   # e.g., ['2025-12-25']

    # Safely get entries from the child table
    calendar_settings = loan_application.get("calendar_settings") or []

    for entry in calendar_settings:
        if entry.skipped_type == "Days" and entry.day:
            skipped_days.append(entry.day)
        elif entry.skipped_type == "Date" and entry.date:
            skipped_dates.append(frappe.utils.getdate(entry.date).strftime('%Y-%m-%d'))

    # Manual mapping to guarantee Monday=0 ... Sunday=6
    day_map = {
        'Monday': 0,
        'Tuesday': 1,
        'Wednesday': 2,
        'Thursday': 3,
        'Friday': 4,
        'Saturday': 5,
        'Sunday': 6
    }

    # Convert the list of strings to their respective numbers
    skipped_day_numbers = [day_map[day] for day in skipped_days if day in day_map]

    # frappe.throw(f"Skipped weekdays: {skipped_day_numbers} ")
    return skipped_day_numbers


def to_date_safe(dt):
    if isinstance(dt, datetime.date):
        return dt
    
    return datetime.datetime.strptime(str(dt), "%Y-%m-%d %H:%M:%S").date()

def get_next_date(repayment_dates, txn_date_only):
    """
    Returns the next date after txn_date_only in repayment_dates,
    or "" if there is no next date.
    """
    if txn_date_only in repayment_dates:
        idx = repayment_dates.index(txn_date_only)
        if idx + 1 < len(repayment_dates):
            return repayment_dates[idx + 1]
    return ""

def get_next_date2(repayment_dates, txn_date_only):
    """
    Returns the next date after the LAST occurrence of txn_date_only
    in repayment_dates, or "" if there is no next date.
    """
    if txn_date_only in repayment_dates:
        # get last index instead of first
        idx = len(repayment_dates) - 1 - repayment_dates[::-1].index(txn_date_only)

        if idx + 1 < len(repayment_dates):
            return repayment_dates[idx + 1]

    return ""


def append_transaction_data(output_list, txn, debit, credit, principal_arreas, interest_arreas, principal_paid, interest_paid,interest_paid2, penalty_paid, days_in_arrears, outstanding_balance, principal_paid2, penalty_paid2, unpaid_penalty_arreas=0,
 pp1=0, pp2=0,principal_paid_BF=0,principal_inarr=0,fumular=None, waived_1=0, waived_2=0, waived_3=0):
    penalebalce = max(penalty_paid - penalty_paid2, 0)
    penalty_paidrr = debit
    if debit > 0:
        penalty_paidrr = debit+penalty_paid

    output_list.append({
        "posting_date": txn.get("posting_date"),
        "transaction_id": txn.get("transaction_id"),
        "description": txn.get("description"),
       
        "debit": penalty_paidrr,
        "credit": credit,
        "principal_arreas": principal_arreas,
        "interest_arreas": interest_arreas,
        "principal_paid": principal_paid,
        "principal_paid2": principal_paid2,
        "principal_Overpay": principal_paid_BF,
        "fm":fumular,
        "interest_paid": interest_paid,
        "principal_inarr":principal_inarr,
        "interest_paid2": interest_paid2,
        "penalty_paid": penalty_paid+waived_2,
        "penalty_paid2": penalty_paid2,
        "penalty_paidbl":unpaid_penalty_arreas,
        "days_in_arrears": 0,
        "ppw": pp1,
        "ppw2": pp2,
        "ppw5": waived_1,
        "ppw4": waived_3,
        "outstanding_balance": outstanding_balance
    })
    # if output_list:
    #     output_list.sort(key=lambda x: x["posting_date"])
def add_day_skipping(grace_period_end_date, skipped_days):
    """
    Add one day to grace_period_end_date but skip days in skipped_days.
    
    Parameters:
        grace_period_end_date (str or datetime): Date to start from
        skipped_days (list): List of weekday names to skip, e.g., ["Sunday"]
    
    Returns:
        datetime: The next valid date not in skipped_days
    """
    # Ensure datetime object
    if isinstance(grace_period_end_date, str):
        date_obj = datetime.fromisoformat(grace_period_end_date)
    else:
        date_obj = grace_period_end_date

    # Keep adding a day until it's not a skipped day
    while True:
        date_obj += timedelta(days=1)
        if date_obj.strftime("%A") not in skipped_days:
            break

    return date_obj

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

    loan_interest_expected = loan_interest_expected_[0]["amount"] if loan_interest_expected_ else 0




    if not loan_disbursement:
        frappe.throw("Loan Disbursement record not found for the selected loan.")

    loan_start_date = loan_disbursement[0].disbursement_date
    disbursed_amount = loan_disbursement[0].disbursed_amount

    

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
    total = (((loan_data.collection_fees / 100) / 30) * disbursed_amount * loan_data.loan_tenure) + (((loan_data.loan_interest / 100) / 30) * disbursed_amount * loan_data.loan_tenure);

    loan_interest_expected = total
    running_balance = disbursed_amount + total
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
        "principal_inarr": totals["total_principal_arreas2"],
        "principal_arreas": totals["total_principal_arreas"],
        "interest_arreas": totals["total_interest_arreas"],
        "principal_paid": totals["total_principal_paid"],
        "principal_paid2": totals["total_principal_paid2"],
        "interest_paid": totals["total_interest_paid"],
        "interest_paid2": totals["total_interest_paid2"],
        "principal_Overpay": totals["total_principal_Overpay"],
        "penalty_paid": totals["total_penalty_paid"],
        "penalty_paid2": totals["total_penalty_paid2"],
        "days_in_arrears": totals["total_days_in_arrears"],
        "ppw": totals["ppw_balance"],
        "ppw2": totals["ppw2_balance"],
        "ppw3": totals["ppw3_balance"],
        "ppw4": totals["ppw4_balance"],
        "ppw5": totals["ppw5_balance"],
        "outstanding_balance": totals["last_outstanding_balance"]
    }
    data.append(totals_row)

    return columns, data

def is_skipped_day(date_value, skipped_days):
    """
    Check if a date is in skipped days list.
    skipped_days = ["Sunday", "Saturday"] for example
    """
    # Ensure datetime
    if isinstance(date_value, str):
        date_value = datetime.fromisoformat(date_value)

    day_name = date_value.strftime("%A")
    return day_name in skipped_days

def get_columns():
    return [
        {"label": "Transaction No.", "fieldname": "transaction_id", "fieldtype": "Data", "width": 120},
        {"label": "Date", "fieldname": "posting_date", "fieldtype": "datetime", "width": 100},
        {"label": "Description", "fieldname": "description", "fieldtype": "Data", "width": 160},
        {"label": "Formuli", "fieldname": "fm", "fieldtype": "Data", "width": 160},
        {"label": "Dr", "fieldname": "debit", "fieldtype": "Float", "width": 100},
        {"label": "Cr.", "fieldname": "credit", "fieldtype": "Float", "width": 100},
        {"label": "Principle Arrears", "fieldname": "principal_inarr", "fieldtype": "Float", "width": 130},
        {"label": "Arr. Principle", "fieldname": "principal_arreas", "fieldtype": "Float", "width": 130},
        {"label": "Arr. Interest", "fieldname": "interest_arreas", "fieldtype": "Float", "width": 130},
        {"label": "Arr. Principle Pay", "fieldname": "principal_paid2", "fieldtype": "Float", "width": 130},
        {"label": "Arr. Interest Pay", "fieldname": "interest_paid", "fieldtype": "Float", "width": 130},
        {"label": "Penalty Calculation", "fieldname": "penalty_paid", "fieldtype": "Float", "width": 130},
        {"label": "Penalty Balance", "fieldname": "penalty_paidbl", "fieldtype": "Float", "width": 130},
        {"label": "Days In Arrears", "fieldname": "days_in_arrears", "fieldtype": "Float", "width": 130},
        {"label": "Payment Principle", "fieldname": "principal_paid", "fieldtype": "Float", "width": 130},
        {"label": "Pre-Payment Principle", "fieldname": "principal_Overpay", "fieldtype": "Float", "width": 130},

        {"label": "Payment Interest", "fieldname": "interest_paid2", "fieldtype": "Float", "width": 130},
        {"label": "Payment Penalty", "fieldname": "penalty_paid2", "fieldtype": "Float", "width": 130},

        {"label": "Principle Written off", "fieldname": "ppw", "fieldtype": "Float", "width": 130},
        {"label": "Interest Written off", "fieldname": "ppw2", "fieldtype": "Float", "width": 130},
        {"label": "Penalties  Written off", "fieldname": "ppw3", "fieldtype": "Float", "width": 130},
        {"label": "Interest Waived", "fieldname": "ppw4", "fieldtype": "Float", "width": 130},
        {"label": "Penalties  Waived", "fieldname": "ppw5", "fieldtype": "Float", "width": 130},

        {"label": "Outstanding Balance", "fieldname": "outstanding_balance", "fieldtype": "Float", "width": 150},
    ]
from frappe.utils import getdate
from datetime import timedelta

def get_unpaid_days(start_date, end_date, repayment_dates, skipped_days):

    start_date = getdate(start_date)
    end_date = getdate(end_date)

    skipped_days = [d.lower() for d in skipped_days]

    unpaid_days = []
    current_date = start_date

    while current_date <= end_date:
        if current_date.strftime("%A").lower() not in skipped_days:
            if current_date not in repayment_dates:
                unpaid_days.append(current_date)
        current_date += timedelta(days=1)

    return unpaid_days

def count_valid_days(start_date, end_date, skipped_days):
    """
    skipped_days example: ['Saturday', 'Sunday']
    """
    valid_days = 0
    current_date = start_date + timedelta(days=1)

    while current_date <= end_date:
        if current_date.strftime('%A') not in skipped_days:
            valid_days += 1
        current_date += timedelta(days=1)

    return valid_days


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
    dates_array = []
        
 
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
        Left JOIN `tabLoan Transaction Type` AS transaction_types ON transactions.transaction_type = transaction_types.name
        WHERE transactions.loan = '{loan_id}'
            AND transaction_types.description NOT IN ('Apply Interest')
      

        UNION ALL
  

        SELECT
            repayment.creation AS posting_date,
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
            waive.created_on AS posting_date,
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
            writeoff.date AS posting_date,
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

    repayment_dates = []

    for row in existing_transactions:
        if row.get("description") == "Loan Repayment":
            # posting_date is a datetime → convert to date only (YYYY-MM-DD)
            repayment_dates.append(row["posting_date"].date())

    loanclosure_date = None
    last_date = None
    if repayment_dates:
        
        last_date = repayment_dates[-1]
    else:
        last_date = loan_start_date  # or disbursement_date



    for row in existing_transactions:
        if row.get("description") == "Loan Closure":
            # posting_date is a datetime → convert to date only
            loanclosure_date = row["posting_date"].date()
           
            break  # ensure only one date is captured


    skipped_days = []    # e.g., ['Sunday', 'Saturday']
    skipped_dates = []   # e.g., ['2025-12-25']

    loan_id = filters.loan
    loan_data = frappe.get_doc("Loan Application Plus", loan_id)
    loan_disbursement = frappe.db.get_list("Loan Disbursement", filters={"loan": loan_id}, fields=["disbursement_date", "disbursed_amount"], limit=1)
    loan_interest_expected_ = frappe.db.get_list(
        "Loan Transaction2",
        filters={"loan": loan_id, "transaction_type": 2},
        fields=["amount"],
    )

    # Safely get entries from the child table
    calendar_settings = loan_data.get("calendar_settings") or []

    for entry in calendar_settings:
        if entry.skipped_type == "Days" and entry.day:
            skipped_days.append(entry.day)
        elif entry.skipped_type == "Date" and entry.date:
            skipped_dates.append(frappe.utils.getdate(entry.date).strftime('%Y-%m-%d'))

    loan_interest_expected = loan_interest_expected_[0]["amount"] if loan_interest_expected_ else 0
  



    if not loan_disbursement:
        frappe.throw("Loan Disbursement record not found for the selected loan.")
    from frappe.utils import getdate
    from datetime import timedelta
    loan_start_date = getdate(loan_disbursement[0].disbursement_date)
    disbursed_amount = loan_disbursement[0].disbursed_amount

    grace_period_end_date = loan_start_date + timedelta(days=int(grace_period))
    loan_end_date = loan_start_date + timedelta(days=int(loan_tenure) - 1)
    loan_end_date2 = loan_start_date + timedelta(days=int(loan_tenure) - 2)
    unpaid_days = get_unpaid_days(
        start_date=grace_period_end_date.strftime("%Y-%m-%d"),
        end_date=loan_end_date.strftime("%Y-%m-%d"),
        repayment_dates=repayment_dates,
        skipped_days=skipped_days
    )

    # frappe.throw(str(skipped_days))

    total = (((loan_data.collection_fees / 100) / 30) * disbursed_amount * loan_tenure) + (((loan_data.loan_interest / 100) / 30) * disbursed_amount * loan_tenure);

    last_processed_date = grace_period_end_date

    loan_end_date = last_processed_date + timedelta(days=int(loan_tenure) - 1)

    fdra = -1
    fd_date1 = ""
    fd_date2 = ""
    unpaid_interest_arreas = 0
    unpaid_penalty_arreas = 0
    principal_arreas = 0
    last_posted_date = None
    today_interest = 0
    days_in_arrears = 0
    days_rrr = 0
    total_debit = disbursed_amount + loan_interest_expected
    running_principal_balance = disbursed_amount + total
   
    totals = {
        "total_credit": 0,
        "total_principal_arreas2": 5,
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
        "total_principal_Overpay": 0,
        "last_outstanding_balance": running_principal_balance + loan_interest_expected,
        "total_debit": total_debit,
        "ppw_balance": 0, 
        "ppw2_balance": 0, 
        "ppw3_balance": 0, 
        "ppw4_balance": 0, 
        "ppw5_balance": 0, 
        "total_interest_arreas": 0, 
    }
    penalty_entries = []  # <-- collect here
    unpaid_days_paid = []
    unpaid_days_skipped = []
    totals["total_debit"]=0

    output = []
    initial_outstanding_balance = running_principal_balance + loan_interest_expected
    interest_arreas = 0  # Initialize interest_arreas here
    totaldailpaid = 0
    lastpaidpriciple = 0
    lastpaidpriciple2 = 0
    penalty_paid = 0
    interest_paid2b = 0
    unpaidintrest = 0
    unpaidpenalt = 0
    unpaidpriciple = 0
    principal_inarr1=0
    principal_inarr2=0
    principal_inarr = 0
    principal_inarr3=0
    totals["total_debit"] += (disbursed_amount + total)
    grace_date_repayment_made = False
    for txn in existing_transactions:
        amount = txn.get("amount", 0.0)

        penalty_paid2 = 0
        principal_paid = 0
        principal_paid_BF = 0

        principal_paid2 = 0
        interest_paid = 0
        interest_paid2 = 0
        interest_paid_arrears = 0
        credit = 0
        debit = 0
    
        original_description = txn.get("org_desc","")
        data_skipped = get_skipped_days(loan_data)
        start_date_str  = to_date_safe(loan_start_date)
        repayment_days_length = get_repayment_dates_length(str(start_date_str), grace_period, loan_tenure, data_skipped)
        
        if loan_tenure == 120:
            if repayment_days_length == 80:
                repayment_days_length-= 2
            else:
                repayment_days_length-= 1

        current_date = txn["posting_date"].date() if isinstance(txn["posting_date"], datetime.datetime) else txn["posting_date"]
        daily_interest = disbursed_amount * ((interestrater / 100) / 30)
        daily_interest2 = disbursed_amount * ((interestrater / 100) / 30)
        grace_period_interest = grace_period * daily_interest
        total_interest = ((loan_tenure - grace_period) * daily_interest) + grace_period_interest
        constant_due_amount = (disbursed_amount + total) / (repayment_days_length)     
        last_posted_date = current_date
        today = datetime.datetime.today()
        daily_interest_p2 = ((disbursed_amount + total) / (repayment_days_length))-daily_interest
        daily_interest_p = round((daily_interest_p2),0) 
        daily_interest_p2 = daily_interest_p  
        
        #frappe.throw(str(constant_due_amount))
        #frappe.throw(str(totals["total_debit"]))
      
        grace_period_days = grace_period

        if payment_intervals == "Weeks":
            grace_period_days=7
            grace_period = 7
        elif payment_intervals == "Months":
            grace_period_days=30
            grace_period = 30
        

        loan_start_date_str = start_date_str
        loan_start_date = getdate(loan_start_date_str)
        grace_period_end_date = loan_start_date + timedelta(days=grace_period_days)
        
        if today.weekday() == 1:
            daily_interest = (daily_interest * (len(skipped_days)+1))
        isskippale = 0
        if today.weekday() == 5 or today.weekday() == 6:
            isskippale = 1
        

        arrears_txn = {}
        if txn["description"] not in ('Disburserment', 'Arreas'):

            if txn["posting_date"].weekday() == 0:
                daily_interest = daily_interest * (len(skipped_days)+1)
                daily_interest_p = ((disbursed_amount + total_interest) / (repayment_days_length)) - daily_interest2
            else:
                daily_interest = daily_interest2                
                daily_interest_p = ((disbursed_amount + total_interest) / (repayment_days_length)) - daily_interest2


 

            if txn["description"] in ("Arreas"):
                if grace_date_repayment_made:
                    continue
                if  current_date == to_date_safe(grace_period_end_date) and grace_date_repayment_made == False: 
                    if grace_period_days > 0:
                        grace_date_repayment_made = True
                        if isinstance(txn["posting_date"], str):
                            txn_date = datetime.datetime.strptime(txn["posting_date"], "%Y-%m-%d").date()
                        else:
                            txn_date = txn["posting_date"]
                        next_day = txn_date - datetime.timedelta(days=1)
                        posting_datetime = datetime.datetime.combine(next_day, datetime.time(23, 0))
                        unpaidintrest += daily_interest2*(grace_period_days)
                        daily_interest_p = daily_interest_p2 - unpaidintrest
                        arrears_txn = {
                            "posting_date": posting_datetime,
                            "description": "Arreas",
                            "amount": interest_arreas + unpaidpriciple,
                            "credit": 0,
                            "principal_arreas": unpaidpriciple,
                            "interest_arreas": unpaidintrest,
                            "penalty": 0,
                            "days_in_arrears": days_in_arrears,
                            "outstanding_balance" : running_principal_balance,
                            "transaction_id": f"ARRc-{frappe.generate_hash(length=8)}",
                            "org_desc": "Generated due to insufficient repayment"
                        }
                        output.append(arrears_txn)
                        # frappe.throw(str(current_date)+"---"+str(to_date_safe(today).date()))
                        if current_date == to_date_safe(today).date():

                            continue    
                    else:
                        daily_interest_p = daily_interest_p2
                            
                if isinstance(txn["posting_date"], str):
                    txn_date = datetime.datetime.strptime(txn["posting_date"], "%Y-%m-%d").date()
                else:
                    txn_date = txn["posting_date"]

                if txn["posting_date"].weekday() == 0:
                   
                    daily_interest = daily_interest2 * (len(skipped_days)+1)
                  
                    daily_interest_p = ((disbursed_amount + total_interest) / (repayment_days_length)) - daily_interest
                    
                else:
                    daily_interest = daily_interest2
                 
                    # daily_interest_p = ((disbursed_amount + total_interest) / (repayment_days_length)) - daily_interest


                if daily_interest_p > 0:
                    unpaidpriciple += (daily_interest_p) 
                else:
                    unpaidpriciple += (daily_interest_p) 

                penalty_paid  += (1.25/100)/30*((unpaidpriciple))
                running_principal_balance += (1.25/100)/30*((unpaidpriciple))   
                unpaidintrest += (daily_interest) 
                unpaid_interest_arreas += daily_interest
                unpaid_penalty_arreas += penalty_paid
                append_transaction_data(
                output, txn, debit, credit, unpaidpriciple, unpaidintrest, principal_paid, interest_paid,interest_paid2, penalty_paid, days_in_arrears,
                running_principal_balance ,principal_paid2,penalty_paid2,unpaid_penalty_arreas
                )
            elif txn["description"] in ("Penalty"):
                unpaid_penalty_arreas += amount
                debit = amount
                append_transaction_data(
                output, txn, debit, credit, principal_arreas, unpaidintrest, principal_paid, interest_paid,interest_paid2, penalty_paid, days_in_arrears,
                running_principal_balance ,principal_paid2,penalty_paid2
                )
    
            elif txn["description"] in ("Loan Repayment",):

               
                days_in_arrears_cc = 0
                days_rrr =0
                
                if isinstance(txn["posting_date"], str):
                    txn_date = getdate(txn["posting_date"])
                elif isinstance(txn["posting_date"], datetime.datetime):
                    txn_date = txn["posting_date"].date()
                else:
                    txn_date = txn["posting_date"]
                txn_date_only = txn_date.date() if isinstance(txn_date, datetime.datetime) else txn_date

   
                # --- Ensure last_processed_date is DATE ---
                if isinstance(last_processed_date, datetime.datetime):
                    last_processed_date = last_processed_date.date()

                # Generate arrears for skipped/unpaid dates
                check_date = last_processed_date + timedelta(days=1)
              
                if current_date > to_date_safe(grace_period_end_date):
                    check_date = last_processed_date 

   
                if current_date >= to_date_safe(grace_period_end_date):
                    last_processed_date =  txn_date
               
                            

                        


                in_after = 0
                arrears_txnsPr = []

                if txn_date >= loan_end_date2:

                    if 1:
                        fd_date2b = fd_date2
                        if txn_date == last_date:
                            # frappe.throw(str(txn_date) + "---" + str(last_date)+ "---" + str(fd_date2))
                            in_after=1
                            fd_date2 = last_date
                            is_duplicate_day = loanclosure_date
                           
                        else:  
                            is_duplicate_day = get_next_date(repayment_dates, fd_date2)

                            if fd_date2 in unpaid_days_skipped:
                                is_duplicate_day = get_next_date2(repayment_dates, fd_date2)


                            else:
                                is_duplicate_day = get_next_date(repayment_dates, fd_date2)



                     
                        if fd_date2 < loan_end_date2:
                            fd_date2 = loan_end_date2 + timedelta(days=1)

                        penalty_date = fd_date2
                        penalty_date2 = fd_date2b

                        if txn_date == (last_date - timedelta(days=1)):
                            running_principal_balance -= txn["amount"]
                            # frappe.throw()+"----"+str(last_date)+"----"+str(running_principal_balance))
                            


                        

                        if penalty_date != is_duplicate_day:


                            if is_duplicate_day:
                                if in_after ==1:
                                    while penalty_date2 < txn_date:

                                        if penalty_date2.strftime("%A").lower() in [d.lower() for d in skipped_days]:
                                            penalty_date2 += timedelta(days=1)
                                            continue

                                        posting_datetime = datetime.datetime.combine(
                                            penalty_date2, datetime.time(23, 0)
                                        )

                                        # Daily arrears (example values from original code)
                                        daily_interest_arrears = 10.0
                                        daily_principal_arrears = 5.0

                                        penalty_paid = (1.25 / 100) / 30 * principal_inarr
                                        totals["total_penalty_paid"] += (1.25 / 100) / 30 * principal_inarr
                                        running_principal_balance += penalty_paid
                                        unpaid_penalty_arreas += penalty_paid
                                        penalebalce = max(penalty_paid - penalty_paid2, 0)

                                        if unpaidintrest < 0:
                                            unpaidintrest = 0

                                        # Count valid arrears days (skipping skipped weekdays)
                                       
                                        temp_date = last_processed_date + timedelta(days=1)

                                        # while temp_date <= penalty_date2:
                                        #     if temp_date.strftime("%A").lower() not in [d.lower() for d in skipped_days]:
                                        #         days_in_arrears += 1
                                        #     temp_date += timedelta(days=1)
                                       
                                        days_in_arrears += 1

                                        # Build arrears transaction
                                        totals["total_debit"] += penalty_paid

                                        
                                        arrears_txnP = {
                                            "posting_date": posting_datetime,
                                            "description": "Penalties",
                                            "amount": interest_arreas + unpaidpriciple + principal_arreas,
                                            "debit": penalty_paid,
                                            "principal_arreas": unpaidpriciple,
                                            "interest_arreas": unpaidintrest,
                                            "penalty_paidbl": unpaid_penalty_arreas,
                                            "days_in_arrears": days_in_arrears,
                                            "penalty_paid": penalty_paid,
                                            "outstanding_balance": running_principal_balance,
                                            "transaction_id": f"PNLT-GN-2-{frappe.generate_hash(length=8)}",
                                            "org_desc": "Generated due to Loan Closure"
                                        }
                                     
                                        output.append(arrears_txnP)


                                        

                                        penalty_entries.append(arrears_txnP)
                                        fd_date1 = posting_datetime.date()

                                        penalty_date2 += timedelta(days=1)
                                    

                                while penalty_date < is_duplicate_day:

                                    if penalty_date.strftime("%A").lower() in [d.lower() for d in skipped_days]:
                                        penalty_date += timedelta(days=1)
                                        continue

                                    posting_datetime = datetime.datetime.combine(
                                        penalty_date, datetime.time(23, 0)
                                    )

                                    # Daily arrears (example values from original code)
                                    daily_interest_arrears = 10.0
                                    daily_principal_arrears = 5.0

                                    penalty_paid = (1.25 / 100) / 30 * principal_inarr
                                    totals["total_penalty_paid"] += (1.25 / 100) / 30 * principal_inarr
                                    running_principal_balance += penalty_paid
                                    unpaid_penalty_arreas += penalty_paid
                                    penalebalce = max(penalty_paid - penalty_paid2, 0)

                                    if unpaidintrest < 0:
                                        unpaidintrest = 0

                                    # Count valid arrears days (skipping skipped weekdays)
                                    
                                    temp_date = last_processed_date + timedelta(days=1)

                                    # while temp_date <= penalty_date:
                                    #     if temp_date.strftime("%A").lower() not in [d.lower() for d in skipped_days]:
                                    #         days_in_arrears += 1
                                    #     temp_date += timedelta(days=1)
                                    
                                    days_in_arrears += 1
                                    # Build arrears transaction
                                    totals["total_debit"] += penalty_paid
                                    
                                    arrears_txnP = {
                                        "posting_date": posting_datetime,
                                        "description": "Penalties",
                                        "amount": interest_arreas + unpaidpriciple + principal_arreas,
                                        "debit": penalty_paid,
                                        "principal_arreas": unpaidpriciple,
                                        "interest_arreas": unpaidintrest,
                                        "penalty_paidbl": unpaid_penalty_arreas,
                                        "days_in_arrears": days_in_arrears,
                                        "penalty_paid": penalty_paid,
                                        "outstanding_balance": running_principal_balance,
                                        "transaction_id": f"PNLT-GN-L-{frappe.generate_hash(length=8)}",
                                        "org_desc": "Generated due to Loan Closure"
                                    }
                                    if in_after == 1:
                                        arrears_txnsPr.append(arrears_txnP)
                                    else:
                                        output.append(arrears_txnP)


                                    

                                    penalty_entries.append(arrears_txnP)
                                    fd_date1 = posting_datetime.date()

                                    penalty_date += timedelta(days=1)
                                    
                        else:
                            unpaid_days_skipped.append(penalty_date)

                            


                fffgtr = 0
                credit = amount
             
                if txn["posting_date"].weekday() == 0 and current_date > to_date_safe(grace_period_end_date):
                    daily_interest = daily_interest2 * (len(skipped_days)+1)
                    daily_interest_p = ((disbursed_amount + total_interest) / repayment_days_length) - daily_interest
                else:
                    daily_interest = daily_interest2
                    daily_interest_p = ((disbursed_amount + total) / (repayment_days_length)) - daily_interest



                if  current_date >= to_date_safe(grace_period_end_date) and grace_date_repayment_made == False: 
                    if grace_period_days > 0:
                        if isinstance(txn["posting_date"], str):
                            txn_date = datetime.datetime.strptime(txn["posting_date"], "%Y-%m-%d").date()
                        else:
                            txn_date = txn["posting_date"]
                        # frappe.throw(str(daily_interest))
                        yy=1
                        
                        if current_date > to_date_safe(grace_period_end_date):

                            yy=2
                        next_day = txn_date - datetime.timedelta(days=yy)
                        posting_datetime = datetime.datetime.combine(next_day, datetime.time(23, 0))
                        
                        unpaidintrest += daily_interest2*(grace_period_days)
                        daily_interest_p = daily_interest_p2 - unpaidintrest
                        arrears_txn = {
                            "posting_date": posting_datetime,
                            "description": "Arreas",
                            "amount": interest_arreas + unpaidpriciple,
                            "debit": 0,
                            "principal_arreas": unpaidpriciple,
                            "interest_arreas": unpaidintrest,
                            "outstanding_balance" : running_principal_balance,
                            "penalty": 0,
                            "days_in_arrears": days_in_arrears,
                            "transaction_id": f"ARRa-{frappe.generate_hash(length=8)}",
                            "org_desc": "Generated due to insufficient repayment"
                        }
                        output.append(arrears_txn)  
                        
                        grace_date_repayment_made = True
                    else:
                        daily_interest_p = daily_interest_p2
                        days_in_arrears = 0 

                else:
                    running_principal_balance -= txn["amount"]
                                
                while getdate(check_date) < getdate(txn_date):
                    if check_date not in repayment_dates:
                        weekday_name = check_date.strftime("%A")

                        if weekday_name.lower() not in [d.lower() for d in skipped_days]:
                            posting_datetime = datetime.datetime.combine(check_date, datetime.time(23, 0))

                            # Calculate daily interest
                            if posting_datetime.weekday() == 0:
                                daily_interest = daily_interest2 * (len(skipped_days) + 1)
                                if check_date == grace_period_end_date:
                                    daily_interest_p = ((disbursed_amount + total_interest) / repayment_days_length) - (daily_interest + unpaidintrest)
                                else:
                                    daily_interest_p = ((disbursed_amount + total_interest) / repayment_days_length) - daily_interest
                            else:
                                if posting_datetime.date() == loan_end_date2 and loan_end_date2.weekday() == 5:
                                    daily_interest = daily_interest2 * 2
                                else:
                                    daily_interest = daily_interest2

                                if check_date == grace_period_end_date:
                                    daily_interest_p = ((disbursed_amount + total_interest) / repayment_days_length) - (daily_interest + unpaidintrest)
                                else:
                                    daily_interest_p = ((disbursed_amount + total_interest) / repayment_days_length) - daily_interest

                            daily_interest_arrears = daily_interest
                            daily_principal_arrears = daily_interest_p

                            if check_date <= loan_end_date2:
                                principal_inarr1 += daily_principal_arrears

                                fdra = 0
                                fd_date1 = posting_datetime.date()

                                unpaidintrest += daily_interest_arrears
                                unpaidpriciple += daily_principal_arrears

                                
                                unpaid_penalty_arreas += penalty_paid
                                penalebalce = max(penalty_paid - penalty_paid2, 0)

                                if unpaidintrest < 0:
                                    unpaidintrest = 0

                                principal_inarr = principal_inarr1 - principal_inarr2
                                if principal_inarr < 1:
                                    principal_inarr = 0
                                hover_text = f"({principal_inarr1}) - ({principal_inarr2}): {principal_inarr}"
                                penalty_paid = (1.25 / 100) / 30 * principal_inarr
                                
                                totals["total_debit"] += penalty_paid
                                totals["total_penalty_paid"] += penalty_paid
                                unpaid_penalty_arreas += penalty_paid
                                running_principal_balance += penalty_paid
                                totals["total_principal_Overpay"] += principal_paid_BF
                                days_rrr = 0
                                if days_rrr == 0:
                                    days_rrr = 1
                                    if  principal_inarr > 0:
                                        days_in_arrears += 1
                                    else:
                                        days_in_arrears = 0

                                arrears_txn = {
                                    "posting_date": posting_datetime,
                                    "description": "Arreas",
                                    "amount": interest_arreas + unpaidpriciple + principal_arreas,
                                    "debit": penalty_paid,
                                    "principal_arreas": unpaidpriciple,
                                    "interest_arreas": unpaidintrest,
                                    "penalty_paidbl": unpaid_penalty_arreas,
                                    "days_in_arrears": days_in_arrears,
                                    "penalty_paid": penalty_paid,
                                    "principal_Overpay": principal_paid_BF,
                                    "fm": hover_text,
                                    "principal_inarr": principal_inarr,
                                    "outstanding_balance": running_principal_balance,
                                    "transaction_id": f"ARR-MISS-{frappe.generate_hash(length=8)}",
                                    "org_desc": "Generated due to skipped/unpaid date",
                                }

                                output.append(arrears_txn)
                                days_in_arrears_cc = 1

                    # ALWAYS move forward to avoid infinite loop
                    check_date += timedelta(days=1)



                    
                # frappe.throw(str(current_date)+"--"+str(grace_period_end_date))

                if (grace_period == 0 or current_date >= to_date_safe(grace_period_end_date)) :
                    if  not is_skipped_day(current_date, skipped_days):
                        credit = amount
                        payment_allocation = credit
                        if txn_date != last_date:
                            running_principal_balance -= txn["amount"]
                        else:
                            running_principal_balance += 0

                        # 1. Pay Penalty Arrears
                        if payment_allocation > 0 and unpaid_penalty_arreas <= payment_allocation:
                            penalty_paid2 = unpaid_penalty_arreas
                            penalty_paid -= penalty_paid2
                            if penalty_paid < 0 :
                                penalty_paid=0
                            unpaid_penalty_arreas -= penalty_paid2
                            payment_allocation -= penalty_paid2
                            
                         
                        elif payment_allocation > 0:
                            penalty_paid2 = payment_allocation
                            penalty_paid -= penalty_paid2
                         
                            if penalty_paid < 0 :
                                penalty_paid=0
                            unpaid_penalty_arreas -= penalty_paid2
                            payment_allocation = 0
                        

                        # 2. Pay Interest Arrears
                        if payment_allocation > 0 and unpaidintrest <= payment_allocation:
                            interest_paid_arrears = unpaidintrest
                            interest_paid += unpaidintrest
                            unpaidintrest -= interest_paid_arrears
                            payment_allocation -= interest_paid_arrears
                         
                        elif payment_allocation > 0:
                            interest_paid_arrears = payment_allocation
                            interest_paid += payment_allocation
                            unpaidintrest -= interest_paid_arrears
                            payment_allocation = 0
                           
                        if isinstance(txn_date, datetime.datetime): txn_date = txn_date.date()
                        if isinstance(loan_end_date2, datetime.datetime): loan_end_date2 = loan_end_date2.date()
                        day_name = txn_date.strftime("%A")
                        if txn_date <= loan_end_date2 and txn_date_only not in dates_array   and day_name not in skipped_days:
                            # frappe.throw(str(daily_interest))



                            if payment_allocation >= daily_interest:
                                interest_paid_today = daily_interest
                                interest_paid2 += interest_paid_today
                                interest_paid2b += interest_paid_today
                                payment_allocation -= interest_paid_today
                                             
                            else:
                                interest_paid_today = payment_allocation
                                unpaidintrest  += (daily_interest - interest_paid_today)
                                interest_paid2 += interest_paid_today
                                interest_paid2b += interest_paid_today
                                payment_allocation = 0
                      

                        # 4. Pay Principal Arrears
                        if payment_allocation >= unpaidpriciple :
                            principal_paid_arrears = unpaidpriciple
                            unpaidpriciple -= principal_paid_arrears
                            principal_paid2 += principal_paid_arrears
                            payment_allocation -= principal_paid_arrears
                           
                            principal_inarr2 += (principal_paid_arrears)
                         
                        else:
                            principal_paid_arrears = payment_allocation
                            unpaidpriciple -= principal_paid_arrears
                            principal_paid2 += principal_paid_arrears
                            payment_allocation = 0
                           
                            principal_inarr2 += (principal_paid_arrears)
                       

                        # 5. Pay Current Principal

                        if txn_date <= loan_end_date2 and txn_date_only not in dates_array:

                            if payment_allocation == daily_interest_p:
                               
                                principal_paid_BF = payment_allocation
                                principal_inarr1 += principal_paid_BF
                                principal_paid_current = payment_allocation
                                principal_paid += principal_paid_current
                                payment_allocation -= principal_paid_current

                                # frappe.throw(str(daily_interest_p))
                            elif payment_allocation > daily_interest_p:
                               
                                principal_paid_BF = payment_allocation-daily_interest_p
                                totals["total_principal_Overpay"] += principal_paid_BF
                                
                                principal_paid_current = daily_interest_p
                                principal_paid += principal_paid_current
                                payment_allocation -= principal_paid_current
                                principal_inarr1 += (principal_paid)
                                principal_inarr2 += (principal_paid+principal_paid_BF)
                                
                                # frappe.throw(str(daily_interest_p))
                            else:
                                
                                principal_paid_current = payment_allocation

                                principal_paid_BF = 0

                                if payment_allocation == 0:

                                    if txn["posting_date"].weekday() == 0 and current_date > to_date_safe(grace_period_end_date):
                                        daily_interest = daily_interest2 * (len(skipped_days)+1)
                                        daily_interest_p = ((disbursed_amount + total) / (repayment_days_length)) - daily_interest
                                    else:
                                        daily_interest = daily_interest2
                                        daily_interest_p = ((disbursed_amount + total) / (repayment_days_length)) - daily_interest
                                        
                                    # if txn_date == datetime.date(2025, 9, 8):
                                                     
                                    #    frappe.throw(str(daily_interest_p))
                                    if day_name not in skipped_days:

                                        unpaidpriciple  += daily_interest_p 
                                        # frappe.throw(str(daily_interest_p2))
                                else:

                                    unpaidpriciple  += (daily_interest_p - principal_paid_current)
                                    # if txn_date == datetime.date(2025, 7, 15):
                                    #     frappe.throw(str(daily_interest_p))
                              

                                principal_paid += principal_paid_current
                                if check_date <= loan_end_date2:
                                    principal_inarr1 += daily_interest_p-payment_allocation
                                payment_allocation = 0
                        
                        else:
                            
                            principal_paid_current = payment_allocation
                            principal_paid += principal_paid_current
                            payment_allocation -= principal_paid_current
                            totals["total_principal_Overpay"] += payment_allocation
                            d=0
                            # if txn["posting_date"].date() not in unpaid_days:

                            #     unpaidpriciple  += (daily_interest_p - principal_paid_current)
                            
                            #     principal_paid += principal_paid_current
                            #     payment_allocation = 0
              

                          
                        principal_inarr = principal_inarr1 - principal_inarr2
                        if principal_inarr <1:
                            principal_inarr=0
                        hover_text = f"({principal_inarr1}) - ({principal_inarr2}): {principal_inarr}"

                        # frappe.throw(str(principal_inarr1)+"---"+str(principal_inarr2)+"--"+str(principal_inarr))



                    else:
                        credit = amount
                        payment_allocation = credit
                        if txn_date != last_date:
                            running_principal_balance -= txn["amount"]
                        else:
                            running_principal_balance += 0

                        # 1. Pay Penalty Arrears
                        if payment_allocation > 0 and unpaid_penalty_arreas <= payment_allocation:
                            penalty_paid2 = unpaid_penalty_arreas
                            penalty_paid -= penalty_paid2
                            if penalty_paid < 0 :
                                penalty_paid=0
                            unpaid_penalty_arreas -= penalty_paid2
                            payment_allocation -= penalty_paid2
                            
                         
                        elif payment_allocation > 0:
                            penalty_paid2 = payment_allocation
                            penalty_paid -= penalty_paid2
                            if penalty_paid < 0 :
                                penalty_paid=0
                            unpaid_penalty_arreas -= penalty_paid2
                            
                            payment_allocation = 0
                        

                        # 2. Pay Interest Arrears
                        if payment_allocation > 0 and unpaidintrest <= payment_allocation:
                            interest_paid_arrears = unpaidintrest
                            interest_paid += unpaidintrest
                            unpaidintrest -= interest_paid_arrears
                            payment_allocation -= interest_paid_arrears
                         
                        elif payment_allocation > 0:
                            interest_paid_arrears = payment_allocation
                            interest_paid += payment_allocation
                            unpaidintrest -= interest_paid_arrears
                            payment_allocation = 0
                           
                        if isinstance(txn_date, datetime.datetime): txn_date = txn_date.date()
                        if isinstance(loan_end_date2, datetime.datetime): loan_end_date2 = loan_end_date2.date()
                        day_name = txn_date.strftime("%A")
                        if txn_date <= loan_end_date2 and txn_date_only not in dates_array   and day_name not in skipped_days:
                            gg=0
                      

                        # 4. Pay Principal Arrears
                        # frappe.throw(str(unpaidpriciple))
                        if payment_allocation >= unpaidpriciple :
                            principal_paid_arrears = unpaidpriciple
                            unpaidpriciple -= principal_paid_arrears
                            principal_paid2 += principal_paid_arrears
                            payment_allocation -= principal_paid_arrears
                           
                            principal_inarr2 += (principal_paid_arrears)
                         
                        else:
                            principal_paid_arrears = payment_allocation
                            unpaidpriciple -= principal_paid_arrears
                            principal_paid2 += principal_paid_arrears
                            payment_allocation = 0
                           
                            principal_inarr2 += (principal_paid_arrears)
                      
                       

                   

                        if payment_allocation > 0:
                           
                            principal_paid_BF = payment_allocation
                            totals["total_principal_Overpay"] += principal_paid_BF
                            
                            principal_paid_current = 0
                            principal_paid += 0
                            payment_allocation -= principal_paid_BF
                            principal_inarr1 += (0)
                            principal_inarr2 += (principal_paid_BF)
                                
                                # frappe.throw(str(daily_interest_p))
                            
              

                          
                        principal_inarr = principal_inarr1 - principal_inarr2
                        if principal_inarr <1:
                            principal_inarr=0
                        hover_text = f"({principal_inarr1}) - ({principal_inarr2}): {principal_inarr}"

                  

                    append_transaction_data(output, txn, debit, credit, principal_arreas, interest_arreas, principal_paid, interest_paid, interest_paid2, penalty_paid, days_in_arrears, running_principal_balance, principal_paid2, penalty_paid2, unpaid_penalty_arreas, 0, 0, principal_paid_BF, principal_inarr, hover_text)
                    if in_after ==1:
                        for txn in arrears_txnsPr:
                            txn["principal_arreas"] = unpaidpriciple
                            txn["interest_arreas"] = unpaidintrest


                        output.extend(arrears_txnsPr)


                    txn_date2d = txn_date
 

               
                    is_duplicate_day2 = False
                    is_duplicate_day = get_next_date(repayment_dates, txn["posting_date"].date())
                    new_date = txn["posting_date"].date()
                    if txn["posting_date"].date() == is_duplicate_day:
                        # frappe.throw(str(txn["posting_date"].date())+"----"+str(is_duplicate_day))
                        is_duplicate_day2 = True
                    else:
                        is_duplicate_day2 = False

                    if new_date not in unpaid_days:
                        unpaid_days.append(new_date)
                        fd_date2 = txn["posting_date"].date()
                    else:
                        is_duplicate_day2 = False


                    if not is_duplicate_day2 and not is_skipped_day(current_date, skipped_days):
                        if unpaidpriciple > 0  :
                      
                            if isinstance(txn["posting_date"], str):
                                txn_date = datetime.datetime.strptime(txn["posting_date"], "%Y-%m-%d").date()
                            elif isinstance(txn["posting_date"], datetime.datetime):
                                txn_date = txn["posting_date"].date()
                            else:
                                txn_date = txn["posting_date"]


                            # Ensure last_processed_date is a date object
                            if isinstance(last_processed_date, datetime.datetime):
                                last_processed_date_date = last_processed_date.date()
                            else:
                                last_processed_date_date = last_processed_date

                            # Calculate days in arrears based on the gap from last_processed_date
                          

                            posting_datetime = datetime.datetime.combine(txn_date, datetime.time(23, 0))
                            if posting_datetime.date() <= loan_end_date2:
                                penalty_paid = (1.25/100)/30 * principal_inarr
                                totals["total_penalty_paid"] += (1.25 / 100) / 30 * principal_inarr
                                running_principal_balance += penalty_paid
                                unpaid_penalty_arreas += penalty_paid
                                penalebalce = max(penalty_paid - penalty_paid2, 0)
                                if unpaidintrest < 0:
                                    unpaidintrest = 0
                                last_processed_date = posting_datetime
                                totals["total_debit"] += penalty_paid

                                if  principal_inarr > 0:
                                    days_in_arrears += 1
                                else:
                                    days_in_arrears = 0
                               
                                arrears_txn = {
                                    "posting_date": posting_datetime,
                                    "description": "Arreas",
                                    "amount": interest_arreas + unpaidpriciple + principal_arreas,
                                    "debit": penalty_paid,
                                    "principal_arreas": unpaidpriciple,
                                    "interest_arreas": unpaidintrest,
                                    "penalty_paidbl": unpaid_penalty_arreas,
                                    "penalty_paid": penalty_paid,
                                    "days_in_arrears": days_in_arrears,
                                    "principal_inarr": principal_inarr,
                                    "outstanding_balance": running_principal_balance,
                                    "transaction_id": f"ARRb-{frappe.generate_hash(length=8)}",
                                    "org_desc": "Generated due to insufficient repayment"
                                }
                                output.append(arrears_txn)
                            else:
                                ghhtt=0
                        else:
                            days_in_arrears = 0

                    from frappe.utils import nowdate
                    if txn_date2d == last_date and last_date < loan_end_date2:
                        if not loanclosure_date:
                            loanclosure_date = nowdate()
                        loanclosure_date = getdate(loanclosure_date)

                        if last_date < loan_end_date2:
                            check_date = last_date + timedelta(days=1)
                            while check_date < loanclosure_date:
                                weekday_name = check_date.strftime("%A")

                                if weekday_name.lower() not in [d.lower() for d in skipped_days]:
                                    posting_datetime = datetime.datetime.combine(check_date, datetime.time(23, 0))


                                    if posting_datetime.weekday() == 0:
                                        daily_interest = daily_interest2 * (len(skipped_days)+1)
                                    else:
                                        daily_interest = daily_interest2

                                    daily_principal = max(constant_due_amount - daily_interest, 0)

                                    unpaidintrest += daily_interest
                                    unpaidpriciple += daily_principal

                                    penalty_paid = ((1.25 / 100) / 30) * principal_inarr
                                    totals["total_penalty_paid"] += (1.25 / 100) / 30 * principal_inarr
                                    unpaid_penalty_arreas += penalty_paid
                                    running_principal_balance += penalty_paid

                                    if unpaidintrest < 0:
                                        unpaidintrest = 0
                                    if unpaidpriciple < 0:
                                        unpaidpriciple = 0
                                    if isinstance(last_processed_date, datetime.datetime):
                                        last_processed_date = last_processed_date.date()

                                    if isinstance(check_date, datetime.datetime):
                                        check_date = check_date.date()

                                   


                                    arrears_txn = {
                                        "posting_date": posting_datetime,
                                        "description": "Arrears",
                                        "amount": interest_arreas + unpaidpriciple + principal_arreas,
                                        "debit": penalty_paid,
                                        "principal_arreas": unpaidpriciple,
                                        "interest_arreas": unpaidintrest,
                                        "penalty_paidbl": unpaid_penalty_arreas,
                                        "days_in_arrears": days_in_arrears,
                                        "penalty_paid": penalty_paid,
                                        "outstanding_balance": running_principal_balance,
                                        "transaction_id": f"ARR-MISS-2-CL{frappe.generate_hash(length=8)}",
                                        "org_desc": "Generated between last payment and loan end date"
                                    }

                                    output.append(arrears_txn)

                                check_date += timedelta(days=1)

                    if txn_date_only not in dates_array:
                        dates_array.append(txn_date_only)
                else:
                    credit = amount
                    payment_allocation = credit
                    days_in_arrears = 0
                    principal_paid_BF = 0
                    if txn_date != last_date:
                        running_principal_balance -= txn["amount"]
                    else:
                        running_principal_balance += 0
                    totals["total_principal_Overpay"] += payment_allocation


                    # 5. Pay Current Principal
                    if payment_allocation > 0 and daily_interest_p <= payment_allocation:
                        principal_paid_current = credit
                        principal_paid_BF += principal_paid_current
                        payment_allocation -= principal_paid_current
                        principal_inarr2 += principal_paid_current
                 
                    else:
                        principal_paid_current = payment_allocation
                        principal_paid_BF += principal_paid_current
                        payment_allocation -= principal_paid_current
                        principal_inarr2 += principal_paid_current

                    principal_inarr = principal_inarr1 - principal_inarr2

                    if principal_inarr <1:
                        principal_inarr=0
                        
                    append_transaction_data(output, txn, debit, credit, principal_arreas, interest_arreas, principal_paid, interest_paid, interest_paid2, penalty_paid, days_in_arrears, running_principal_balance, principal_paid2, penalty_paid2, unpaid_penalty_arreas, 0, 0, principal_paid_BF, principal_inarr)

            elif txn["description"] in ( "Waive Loan II-Penalties"):

                debit = -amount
                totals["total_debit"] += debit
                totals["total_penalty_paid"] += -amount
                totals["ppw5_balance"] += amount
                totals["total_principal_Overpay"] += amount
                principal_paid_BF = amount
                penalty_paid2 = -amount
                waived_1 = amount
                waived_2 = -amount

            

     
                running_principal_balance -= amount    
                append_transaction_data(output, txn, debit, credit, principal_arreas, interest_arreas, principal_paid, interest_paid, interest_paid2, 0, days_in_arrears, running_principal_balance, principal_paid2, penalty_paid2, unpaid_penalty_arreas, 0, 0, principal_paid_BF, 0, hover_text, waived_1, waived_2)
            elif txn["description"] in ( "Waive Loan II-Interest"):

                debit = -amount
                totals["total_debit"] += debit
                totals["ppw4_balance"] += amount
                penalty_paid2 += 0
                waived_1 = 0
                waived_2 = 0
                waived_3 = amount
     
                running_principal_balance  -= amount    
                append_transaction_data(output, txn, debit, credit, principal_arreas, interest_arreas, principal_paid, interest_paid, interest_paid2, 0, days_in_arrears, running_principal_balance, principal_paid2, penalty_paid2, unpaid_penalty_arreas, 0, 0, principal_paid_BF, 0, hover_text, waived_1, waived_2, waived_3)

            elif txn["description"] in ( "Write off II-Principle"):
                debit = -amount
                totals["total_debit"] += debit
                totals["ppw_balance"] += amount
                penalty_paid2 += 0
                waived_1 = 0
                waived_2 = 0
                waived_3 = 0
                waived_4 = amount
                principal_arreas2 = -amount
                
     
                running_principal_balance -= amount    
                append_transaction_data(output, txn, debit, credit, principal_arreas2, interest_arreas, principal_paid, interest_paid, interest_paid2, 0, days_in_arrears, running_principal_balance, principal_paid2, penalty_paid2, unpaid_penalty_arreas, waived_4, 0, principal_paid_BF, 0, hover_text, waived_1, waived_2, waived_3)
                


            elif txn["description"] in ( "Write off II-Interest"):
                debit = -amount

                totals["total_debit"] += debit
                totals["ppw2_balance"] += amount
                totals["total_principal_Overpay"] += amount
                principal_paid_BF = amount
                penalty_paid += 0
                waived_1 = 0
                waived_2 = 0
                waived_3 = 0
                waived_4 = 0
                waived_5 = amount
               
                interest_paid += -amount
         
     
                running_principal_balance -= amount    
                append_transaction_data(output, txn, debit, credit, principal_arreas, interest_arreas, principal_paid, interest_paid, interest_paid2, 0, days_in_arrears, totals["last_outstanding_balance"], principal_paid2, penalty_paid2, unpaid_penalty_arreas, 0, waived_5, principal_paid_BF, 0, hover_text, waived_1, waived_2, waived_3)

            elif txn["description"] in ("Reconciliation - Principal "):
                credit = -amount
                totals["total_credit"] += credit
         
                penalty_paid2 += 0
                waived_1 = 0
                waived_2 = 0
                waived_3 = 0
                waived_4 = 0
                principal_arreas2 = amount
                
     
                running_principal_balance -= amount    
                append_transaction_data(output, txn, debit, credit, principal_arreas2, interest_arreas, principal_paid, interest_paid, interest_paid2, 0, days_in_arrears, running_principal_balance, principal_paid2, penalty_paid2, unpaid_penalty_arreas, waived_4, 0, principal_paid_BF, 0, "", waived_1, waived_2, waived_3)
                


            elif txn["description"] in ("Reconciliation - Interest "):
                credit = -amount

                totals["total_credit"] += credit
             
                penalty_paid += 0
                waived_1 = 0
                waived_2 = 0
                waived_3 = 0
                waived_4 = 0
                waived_5 = 0
               
                interest_paid += amount
         
     
                running_principal_balance -= amount    
                append_transaction_data(output, txn, debit, credit, principal_arreas, interest_arreas, principal_paid, interest_paid, interest_paid2, 0, days_in_arrears, totals["last_outstanding_balance"], principal_paid2, penalty_paid2, unpaid_penalty_arreas, 0, waived_5, principal_paid_BF, 0, "", waived_1, waived_2, waived_3)
               

            elif txn["description"]  in ("Loan Closure"):
                # amount = running_principal_balance
                credit = amount
                running_principal_balance -= credit
                payment_allocation = credit
                unpaid_penalty_arreas = (1.25 / 100) / 30 * principal_inarr
                unpaidpriciple = principal_inarr 
                # frappe.throw(str(unpaid_penalty_arreas))
       

                # 1. Pay Penalty Arrears
                if payment_allocation > 0 and unpaid_penalty_arreas <= payment_allocation:
                    penalty_paid2 = unpaid_penalty_arreas
                    penalty_paid -= penalty_paid2
                    if penalty_paid < 0:
                        penalty_paid = 0
                    unpaid_penalty_arreas -= penalty_paid2
                    payment_allocation -= penalty_paid2
               

                elif payment_allocation > 0:
                    penalty_paid2 = payment_allocation
                    penalty_paid -= penalty_paid2
                    if penalty_paid < 0:
                        penalty_paid = 0
                    unpaid_penalty_arreas -= penalty_paid2
                 
                    payment_allocation = 0


                # 2. Pay Interest Arrears
                if payment_allocation > 0 and unpaidintrest <= payment_allocation:
                    interest_paid_arrears = unpaidintrest
                    interest_paid += unpaidintrest
                    unpaidintrest -= interest_paid_arrears
                    payment_allocation -= interest_paid_arrears

                elif payment_allocation > 0:
                    interest_paid_arrears = payment_allocation
                    interest_paid += payment_allocation
                    unpaidintrest -= interest_paid_arrears
                    payment_allocation = 0

                if payment_allocation >= unpaidpriciple:
                    principal_paid_arrears = unpaidpriciple
                    unpaidpriciple -= principal_paid_arrears
                    principal_paid2 += principal_paid_arrears
                    payment_allocation -= principal_paid_arrears
                    principal_inarr1 -= principal_paid_arrears

                else:
                    principal_paid_arrears = payment_allocation
                    unpaidpriciple -= principal_paid_arrears
                    principal_paid2 += principal_paid_arrears
                    payment_allocation = 0
                    principal_inarr1 -= principal_paid_arrears


                if payment_allocation > 0:
                    penalty_paid2 += payment_allocation
                  
                    payment_allocation = 0

              
               
                append_transaction_data(
                output, txn, debit, credit, principal_arreas, unpaidintrest, principal_paid, interest_paid,interest_paid2, penalty_paid, days_in_arrears,
                running_principal_balance ,principal_paid2,penalty_paid2
                )
            elif txn["description"] not in ("Disbursement"):
                debit = amount # Handle other debit transactions
                append_transaction_data(
                output, txn, debit, credit, principal_arreas, unpaidintrest, principal_paid, interest_paid,interest_paid2, penalty_paid, days_in_arrears,
                running_principal_balance ,principal_paid2,penalty_paid2
                )
            

            lastpaidpriciple = principal_paid
            lastpaidpriciple2 = interest_paid2
            if interest_paid2 > daily_interest:
                localalace  =constant_due_amount-principal_paid
                # principal_arreas += localalace
                if localalace >= 0:
                    penalty_paid  += (2.5/100)/30*((localalace))
            totals["total_credit"] += credit
            totals["total_principal_paid"] += principal_paid
            totals["total_principal_paid2"] += principal_paid2
            totals["total_interest_paid"] += interest_paid
            totals["total_interest_paid2"] += interest_paid2 
         
            totals["total_unpaid_interest_arreas"] = unpaid_interest_arreas
            totals["total_unpaid_penalty_arreas"] = unpaid_penalty_arreas
            totals["total_today_interest"] = today_interest
            totals["total_principal_arreas"] = principal_arreas
            totals["total_penalty_paid2"] += penalty_paid2
            totals["total_days_in_arrears"] += days_in_arrears
            totals["last_outstanding_balance"] = running_principal_balance 
            totals["total_principal_arreas2"] = principal_inarr
            totals["total_interest_arreas"] = unpaidintrest
            totals["total_principal_arreas"] = unpaidpriciple
 

    return output, totals
