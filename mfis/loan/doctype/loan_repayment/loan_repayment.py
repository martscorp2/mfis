# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document
import frappe
import requests
import urllib.parse
from frappe.utils import cint, flt
from frappe.utils.background_jobs import enqueue
from mfis.savings.doctype.saving_transaction.saving_transaction import create_deposit_transaction,validate_accounting_period2
from frappe.utils import nowdate
from mfis.clients import send_message_to_clients_opening
class LoanRepayment(Document):
    def validate(self):
        self.validate_company()
        loan = frappe.get_doc("Loan Application Plus", self.loan)

        if not loan:
            frappe.throw(f'Loan ({loan}) is not valid')

        if loan.status != "Running":
            frappe.throw(f'Loan ({loan}) is not Disbursed')

        if self.is_import == 0:
            self.validate_outstanding()

    def validate_company(self):
        if self.get('company', None) is None:
            company = frappe.get_cached_value("Branch", self.get('branch'), "company") or None

            if company is None:
                frappe.throw("Company is required")

            self.update({'company': company})

    def autoname(self):
        if self.external_id:
            self.name = str(self.external_id)

    def on_submit(self):
        # self.status  = "Completed"
        # self.save()
        # send_otp(self)
        # # validate_accounting_period2(self)
        # if self.payment_method == "Savings Account":
        #    create_savings_transactions(self)
        #    create_loan_transaction2(self)
        # else:
        #     create_loan_transaction(self)
       
        loan = frappe.get_doc("Loan Application Plus", self.loan)
      

       

    def validate_outstanding(self):
        outstanding = frappe.db.get_value("Loan Application Plus", self.loan, 'total_outstanding_derived')

@frappe.whitelist()
def retry_failed_repayment(doc):
    doc = frappe.get_doc("Loan Repayment", doc)

    if doc.get('status') == 'Failed':
        create_loan_transaction(doc)

def get_phone_number(table, column, filters):
    query = f"SELECT {column} FROM `tab{table}` WHERE name = %s"
    result = frappe.db.sql(query, filters['name'], as_dict=True)
    if result and result[0].get(column):
        return result[0][column]
    else:
        frappe.throw(f"Client with name {filters['name']} not found")
def get_phone_numberj(filters,filters2):
    get_table_query = "SELECT cltype FROM `tabJoint Account Members` WHERE parent = %s"
    cltype_results = frappe.db.sql(get_table_query, (filters['name'],), as_dict=True)
    
    if not cltype_results:
        return f"Client with name {filters['name']} not found"
    
    mobile_numbers = []
    for cltype_result in cltype_results:
        cltype = cltype_result.get('cltype')
        if not cltype:
            return f"cltype for client {filters['name']} not found"
        
        table_name = f'`tab{cltype}`'
        
        query = f"""
            SELECT cl.mobile as mob
            FROM `tabJoint Account Members` as js
            JOIN {table_name} as cl ON js.client = cl.name
            WHERE js.parent = %s 
        """
        result = frappe.db.sql(query, (filters['name'],), as_dict=True)
        
        if result:
            mobile_numbers.extend([row["mob"] for row in result if row.get("mob")])
    
    if mobile_numbers:
        return ",".join(mobile_numbers)
    else:
        return f"Mobile numbers for client with name {filters['name']} not found"



def get_phone_numberg(filters,filters2):
    get_table_query = "SELECT cltype FROM `tabGroup Account Members` WHERE parent = %s"
    cltype_results = frappe.db.sql(get_table_query, (filters['name'],), as_dict=True)
    
    if not cltype_results:
        return f"Client with name {filters['name']} not found"
    
    mobile_numbers = []
    for cltype_result in cltype_results:
        cltype = cltype_result.get('cltype')
        if not cltype:
            return f"cltype for client {filters['name']} not found"
        
        table_name = f'`tab{cltype}`'
        
        query = f"""
            SELECT cl.mobile as mob
            FROM `tabGroup Account Members` as js
            JOIN {table_name} as cl ON js.client = cl.name
            WHERE js.parent = %s 
        """
        result = frappe.db.sql(query, (filters['name'],), as_dict=True)
        
        if result:
            mobile_numbers.extend([row["mob"] for row in result if row.get("mob")])
    
    if mobile_numbers:
        return ",".join(mobile_numbers)
    else:
        return f"Mobile numbers for client with name {filters['name']} not found"

from datetime import datetime
def send_otp(doc):
    phone_number = get_phone_number("Loan Application Plus", "mobile_contacts", filters={"name": doc.loan})
    client_name = get_phone_number("Loan Application Plus", "client_name", filters={"name": doc.loan})
    principal = doc.amount
    phone_number_clean = urllib.parse.quote(phone_number.replace("-", ""))
    user = frappe.session.user
    ID = frappe.db.get_value('Employee', {'user': user}, 'name')
    posting_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    from mfis.clients import get_last_running_balance
    lb=get_last_running_balance(doc.loan)
    

    try:
        message = (
            f"Loan Payment  UGX {doc.amount:,.0f} With Agent:{ID}, Account:{doc.loan},  Date:{posting_date} "
        )
        send_message_to_clients_opening(
            recipients=phone_number_clean,
            message=message
        )
        # url = f"https://mortarbulksms.online/apisend_uwezo2.php?number={urllib.parse.quote(phone_number)}&name={urllib.parse.quote(message)}"
        # headers = {
        #     'Content-Type': 'application/json',
        #     'Accept': 'application/json',
        #     'Authorization': 'Bearer 68o3IgTdNwAvm0BBGDVeklrdUoJKXDIzRWRpYzRVIP5MKr4CPkpfZJAjc38He1lDtDTGXIJy6BwLkO8x'
        # }

        # response = requests.get(url, headers=headers)
        # response.raise_for_status()

        
    except requests.exceptions.RequestException as e:
        frappe.throw(f"Error sending OTP: {e}")
    except Exception as error:
        frappe.throw(f"An unexpected error occurred: {error}")

def create_savings_transactions(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    if not loan:
        frappe.throw(f"Loan {doc.loan} not found")
    date = frappe.utils.nowdate()
    amount_disbursed = doc.amount
    client_name = f"Loan payment({doc.payment_method}) for {doc.loan}"
    enqueue(
            method=savings_transaction(date, loan, amount_disbursed,client_name),
            queue='long',
            timeout=300,
            now=False,
            job_name=None,
            event=None,
            is_async=True
        )
         
def savings_transaction(date, loan, amount,client_name,trans_type="1"):

    transaction_type = frappe.get_value("Saving Transaction Type", {"type_name": trans_type})
    try:
        saving_transaction = frappe.get_doc({
            'doctype': 'Saving Transaction',
            'account': loan.account_number,
            'transaction_type': transaction_type,
            'posting_date': date,
            'branch': loan.branch,
            'amount': amount,
            'debit': amount,
            'client_account': loan.account_number,  # Ensure this field exists in the Saving Transaction doctype
            'reference': loan.name,
            'description': f'{client_name}',
            'is_parent': 1,
            'allow_charges': 0
        })

        saving_transaction.insert()
        saving_transaction.submit()

    except Exception as e:
        frappe.log_error(f"Error in savings_transaction: {e}")

def retry_failed_repayments():
    while True:
        query = """
        SELECT repayment.loan as loan, repayment.name
        FROM `tabLoan Repayment` as repayment
        LEFT JOIN `tabLoan Application Plus` as loans on repayment.loan = loans.name
        WHERE repayment.status in ('Failed', 'Pending')
        and loans.status = 'Running'
        and repayment.docstatus = 1
        LIMIT 1
        """
        docs = frappe.db.sql(query, as_dict=True)

        if len(docs):
            for doc in docs:
                doc = frappe.get_doc('Loan Repayment', doc.get('name'))
                if doc:
                    create_loan_transaction(doc)
        else:
            break


def create_loan_transaction2(doc, method=None):
    transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Interest Payement"})
    loaner = frappe.get_doc("Loan Application Plus", doc.loan)
    payment_method2 = frappe.get_doc('Savings Account', loaner.clients)
    transaction = frappe.get_doc({
        'doctype': 'Loan Transaction2',
        'loan': doc.loan,
        'transaction_type': transaction_type,
        'created_by': frappe.session.user,
        'branch': doc.branch,
        'amount': doc.amount,
        'credit': doc.amount,
        'reference': f'Savings to loan repayment  - ({payment_method2.name})',
        'description': f'Savings to loan  repayment - ({payment_method2.name})',
        'created_on': doc.created_on,
        'status': 'Approved',
        'payment_method': doc.payment_method,
        'loan_repayment': doc.name,
        'is_import': doc.is_import,
        'external_id': doc.external_id
    })

    try:
        transaction = update_repayment_schedules(transaction)
        transaction.insert(ignore_permissions=True)
        transaction.flags.ignore_permissions = True
        transaction.submit()
        doc.status = "Completed" 
        doc.transaction = transaction.name
    except Exception as e:
        doc.status = "Failed"
        frappe.log_error("Error updating schedules", frappe.get_traceback())

    doc.save()


def create_loan_transaction(doc, method=None):
    from mfis.clients import process_loan_payment
    current_user = frappe.session.user
    process_loan_payment(doc.loan, doc.amount, current_user, doc)
    transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Repayment"})
    payment_method2 = frappe.get_doc('Loan Repayment', doc.get('name'))
    transaction = frappe.get_doc({
        'doctype': 'Loan Transaction2',
        'loan': doc.loan,
        'transaction_type': transaction_type,
        'created_by': current_user,
        'branch': doc.branch,
        'amount': doc.amount,
        'credit': doc.amount,
        'reference': f'{doc.name}-repayment  - ({payment_method2.payment_method})',
        'description': f'{doc.name} repayment - ({payment_method2.payment_method})',
        'created_on': doc.created_on,
        'status': 'Approved',
        'payment_method': doc.payment_method,
        'loan_repayment': doc.name,
        'is_import': doc.is_import,
        'external_id': doc.external_id
    })

    try:
        # transaction = update_repayment_schedules(transaction)
        transaction.insert(ignore_permissions=True)
        transaction.flags.ignore_permissions = True
        transaction.submit()
        doc.status = "Completed"
        doc.transaction = transaction.name
    except Exception as e:
        doc.status = "Failed"
        frappe.log_error("Error updating schedules", frappe.get_traceback())
        # frappe.throw(f'{frappe.get_traceback()}')

    doc.save()


def update_repayment_schedules(doc, method=None):
    doc = _update_repayment_schedules(doc)

    return doc


def _update_repayment_schedules(transaction):
    if frappe.db.exists({"doctype": "Loan Transaction Type", "type_name": "Repayment"}):
        transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Repayment"})

        repayment_schedules = get_repayment_schedules(transaction.loan)

        # enqueue(
        #     method=reset_repayment_schedules,
        #     queue='long',
        #     timeout=300,
        #     now=False,
        #     job_name=None,
        #     is_async=None,
        #     event=None,
        #     repayment_schedules=repayment_schedules
        # )
        # reset_repayment_schedules(repayment_schedules)
        recover_payments(transaction, repayment_schedules)

        # enqueue(
        #     method=recover_payments,
        #     queue='long',
        #     now=False,
        #     job_name=None,
        #     is_async=None,
        #     event=None,
        #     timeout=300,
        #     doc=transaction,
        #     repayment_schedules=repayment_schedules,
        #     transactions=transactions
        # )
        return transaction


def get_repayment_transactions(transaction, transaction_type):
    transactions = frappe.db.get_list("Loan Transaction2", filters={
        "loan": transaction.loan,
        "transaction_type": transaction_type,
        "status": 'Approved',
    },
                                      order_by="created_on asc")
    return transactions


def get_repayment_schedules(loan):
    repayment_schedules = frappe.db.get_list("Loan  Repayment Schedules",
                                             filters={"loan": loan,
                                                      "total_due": [">", 0]
                                                      },
                                             fields=[
                                                 "from_date",
                                                 "principal",
                                                 "principal_repaid_derived",
                                                 "principal_written_off_derived",
                                                 "interest",
                                                 "interest_due",
                                                 "interest_repaid_derived",
                                                 "interest_written_off_derived",
                                                 "interest_waived_derived",
                                                 "fees",
                                                 "fees_repaid_derived",
                                                 "fees_written_off_derived",
                                                 "fees_waived_derived",
                                                 "penalties",
                                                 "penalties_repaid_derived",
                                                 "penalties_written_off_derived",
                                                 "penalties_waived_derived",
                                                 "total_due",
                                                 "name",
                                                 "paid_by_date",
                                                 "due_date"
                                             ],
                                             order_by="name asc"
                                             )

    return repayment_schedules


def recover_payments(doc, repayment_schedules, is_update_transaction=1):
    # if len(transactions) > 0:
    doc.flags.is_recovery = 0
    loan = frappe.get_doc("Loan Application Plus", doc.loan)

    payment_strategy = frappe.db.get_value("Loan Product", loan.loan_product,
                                           ["loan_transaction_processing_strategy", "strategy_name"], as_dict=1)

    if payment_strategy is None:
        frappe.throw("Please add loan transaction processing strategy to loan product")

    doc = process_transaction(repayment_schedules, payment_strategy, doc, is_update_transaction)

    return doc


def process_transaction(repayment_schedules, payment_strategy, doc, is_update_transaction):
    amount = doc.amount
    principal_repaid_derived = 0
    interest_repaid_derived = 0
    penalties_repaid_derived = 0
    fees_repaid_derived = 0
    interest_recovered = 0
    principal_recovered = 0
    penalties_recovered = 0
    fees_recovered = 0

    # loop through repayment schedules
    for repayment_schedule in repayment_schedules:
        if amount <= 0:
            break

        repayment_schedule = frappe.get_doc("Loan  Repayment Schedules", repayment_schedule.name)

        principal = calculate_principal_due(repayment_schedule)
        interest = calculate_interest_due(repayment_schedule)
        fees = calculate_fees_due(repayment_schedule)
        penalties = calculate_penalties_due(repayment_schedule)

        due = principal + interest + fees + penalties

        if due <= 0:
            continue

        # allocate the payment
        if payment_strategy.strategy_name == 'Penalties,Fees,Interest,Principal':
            # penalties
            amount, penalties_repaid_derived = recover_repayment(amount, penalties, penalties_repaid_derived,
                                                                 repayment_schedule, 'penalties_repaid_derived')
            # fees
            amount, fees_repaid_derived = recover_repayment(amount, fees, fees_repaid_derived,
                                                            repayment_schedule, 'fees_repaid_derived')
            # interest
            amount, interest_repaid_derived = recover_repayment(amount, interest, interest_repaid_derived,
                                                                repayment_schedule, 'interest_repaid_derived')
            # principal
            amount, principal_repaid_derived = recover_repayment(amount, principal, principal_repaid_derived,
                                                                 repayment_schedule, 'principal_repaid_derived')

        if payment_strategy.strategy_name == 'Principal,Interest,Penalties,Fees':
            # principal
            amount, principal_repaid_derived = recover_repayment(amount, principal,
                                                                 principal_repaid_derived,
                                                                 repayment_schedule, 'principal_repaid_derived')
            # interest
            amount, interest_repaid_derived = recover_repayment(amount, interest,
                                                                interest_repaid_derived,
                                                                repayment_schedule, 'interest_repaid_derived')
            # penalties
            amount, penalties_repaid_derived = recover_repayment(amount, penalties,
                                                                 penalties_repaid_derived,
                                                                 repayment_schedule, 'penalties_repaid_derived')
            # fees
            amount, fees_repaid_derived = recover_repayment(amount, fees,
                                                            fees_repaid_derived,
                                                            repayment_schedule, 'fees_repaid_derived')

        if payment_strategy.strategy_name == 'Interest,Principal,Penalties,Fees':
            # interest
            amount, interest_repaid_derived = recover_repayment(amount, interest,
                                                                interest_repaid_derived,
                                                                repayment_schedule, 'interest_repaid_derived')

            # principal
            amount, principal_repaid_derived = recover_repayment(amount, principal,
                                                                 principal_repaid_derived,
                                                                 repayment_schedule, 'principal_repaid_derived')

            # penalties
            amount, penalties_repaid_derived = recover_repayment(amount, penalties,
                                                                 penalties_repaid_derived,
                                                                 repayment_schedule, 'penalties_repaid_derived')

            # fees
            amount, fees_repaid_derived = recover_repayment(amount, fees,
                                                            fees_repaid_derived,
                                                            repayment_schedule, 'fees_repaid_derived')

        if calculate_total_due(repayment_schedule) <= 0:
            if repayment_schedule.paid_by_date is None:
                repayment_schedule.paid_by_date = doc.created_on

        total_due = (
                calculate_principal_due(repayment_schedule) +
                calculate_interest_due(repayment_schedule) +
                calculate_fees_due(repayment_schedule) +
                calculate_penalties_due(repayment_schedule))

        repayment_schedule.total_due = total_due

        if cint(repayment_schedule.get("is_arrear", 0)) == 1:
            principal_recovered += (principal - calculate_principal_due(repayment_schedule))
            interest_recovered += (interest - calculate_interest_due(repayment_schedule))
            fees_recovered += (fees - calculate_fees_due(repayment_schedule))
            penalties_recovered += (penalties - calculate_penalties_due(repayment_schedule))

            if flt(total_due, 4) == 0.0000:
                repayment_schedule.is_arrear = 0
                doc.flags.is_recovery = 1
                doc.is_recovery = 1

        repayment_schedule.flags.ignore_permissions = True
    

        if amount <= 0:
            continue
    # frappe.throw(f'Flag {transaction.flags.is_recovery}')
    if is_update_transaction == 1:
        doc.principal_recovered = principal_recovered
        doc.interest_recovered = interest_recovered
        doc.fees_recovered = fees_recovered
        doc.penalties_recovered = penalties_recovered

        doc.principal_repaid_derived = principal_repaid_derived - principal_recovered
        doc.interest_repaid_derived = interest_repaid_derived - interest_recovered
        doc.fees_repaid_derived = fees_repaid_derived - fees_recovered
        doc.penalties_repaid_derived = penalties_repaid_derived - penalties_recovered

    return doc


def reset_repayment_schedules(repayment_schedules):
    if not repayment_schedules:
        frappe.throw("Please disburse the loan to create schedules")

    for repayment_schedule in repayment_schedules:
        # skip grace period
        if is_grace_period(repayment_schedule):
            continue

        # if repayment_schedule.interest_due == 0 and repayment_schedule.total_due <= 0:
        #     continue

        repayment_schedule = frappe.get_doc("Loan  Repayment Schedules", repayment_schedule.name)

        repayment_schedule.total_due = calculate_total_due(repayment_schedule)

        repayment_schedule.principal_repaid_derived = 0
        repayment_schedule.fees_repaid_derived = 0
        repayment_schedule.interest_repaid_derived = 0
        repayment_schedule.penalties_repaid_derived = 0

        repayment_schedule.flags.ignore_permissions = True
        repayment_schedule.save()


def is_grace_period(schedule):
    """
    Check if schedule is a grace period
    """
    return schedule.principal == 0 and schedule.total_due == 0


def calculate_principal_due(schedule):
    """
    Calculates the total principal due for the schedule
    """
    return schedule.get('principal', 0) - schedule.get('principal_written_off_derived', 0) - schedule.get(
        'principal_repaid_derived', 0)


def calculate_interest_due(schedule):
    """
    Calculates the total interest due for the schedule
    """
    return schedule.get('interest_due', 0) - schedule.get('interest_written_off_derived', 0) - schedule.get(
        'interest_repaid_derived', 0) - schedule.get('interest_waived_derived', 0)


def calculate_fees_due(schedule):
    """
    Calculates the total fees due for the schedule
    """
    return schedule.get('fees', 0) - schedule.get('fees_written_off_derived', 0) - schedule.get('fees_repaid_derived',
                                                                                                0) - schedule.get(
        'fees_waived_derived', 0)


def calculate_penalties_due(schedule):
    """
    Calculates the total fees due for the schedule
    """
    return schedule.get('penalties', 0) - schedule.get('penalties_written_off_derived', 0) - schedule.get(
        'penalties_repaid_derived', 0) - schedule.get('penalties_waived_derived', 0)


def calculate_total_due(schedule):
    return (calculate_principal_due(schedule) +
            calculate_interest_due(schedule) +
            calculate_fees_due(schedule) +
            calculate_penalties_due(schedule))


def recover_repayment(amount, repayment, repayment_repaid_derived, repayment_schedule, repayment_type):
    allow_prepayments = frappe.db.get_single_value("Loan Settings", "allow_prepayments")

    if cint(allow_prepayments) == 1:
        amount, repayment_repaid_derived = calculate_repayment(amount, repayment, repayment_repaid_derived,
                                                               repayment_schedule, repayment_type)

    else:
        if repayment_type == 'principal_repaid_derived':
            amount, repayment_repaid_derived = calculate_repayment(amount, repayment, repayment_repaid_derived,
                                                                   repayment_schedule, repayment_type)

        else:
            due_date = frappe.utils.getdate(repayment_schedule.due_date)

            if due_date > frappe.utils.getdate():
                amount, repayment_repaid_derived = amount, 0
            else:
                amount, repayment_repaid_derived = calculate_repayment(amount, repayment, repayment_repaid_derived,
                                                                       repayment_schedule, repayment_type)

    return amount, repayment_repaid_derived


def calculate_repayment(amount, repayment, repayment_repaid_derived, repayment_schedule, repayment_type):
    if amount >= repayment > 0:
        save_repayment_derived(repayment, repayment_schedule, repayment_type)

        repayment_repaid_derived = repayment_repaid_derived + repayment
        amount = amount - repayment
    elif amount < repayment > 0:
        save_repayment_derived(amount, repayment_schedule, repayment_type)

        repayment_repaid_derived = repayment_repaid_derived + amount
        amount = 0
    return amount, repayment_repaid_derived


def save_repayment_derived(repayment, repayment_schedule, repayment_type):
    if repayment_type == 'interest_repaid_derived':
        repayment_schedule.interest_repaid_derived = repayment_schedule.interest_repaid_derived + repayment
    if repayment_type == 'principal_repaid_derived':
        repayment_schedule.principal_repaid_derived = repayment_schedule.principal_repaid_derived + repayment
    if repayment_type == 'penalties_repaid_derived':
        repayment_schedule.penalties_repaid_derived = repayment_schedule.penalties_repaid_derived + repayment
    if repayment_type == 'fees_repaid_derived':
        repayment_schedule.fees_repaid_derived = repayment_schedule.fees_repaid_derived + repayment

def reverse_repayment(doc, method=None):
    exists = frappe.db.exists({"doctype": "Loan Transaction Type", "type_name": "Repayment"})
    if exists:

        transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Repayment"})

        if str(doc.transaction_type) == str(transaction_type):
            #
            repayment_schedules = get_repayment_schedules(doc.loan)

            enqueue(
                method=reset_repayment_schedules(repayment_schedules),
                queue='long',
                timeout=300,
                now=False,
                event=None,
                job_name=None,
                is_async=True
            )

            transactions = get_repayment_transactions(doc, transaction_type)

            enqueue(
                method=recover_payments(doc, repayment_schedules, transactions, is_update_transaction=0),
                queue='long',
                now=False,
                timeout=300,
                event=None,
                job_name=None,
                is_async=True
            )

            # recover_payments(doc, repayment_schedules, transactions, is_update_transaction=0)