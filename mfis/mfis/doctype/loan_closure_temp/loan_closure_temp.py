# Copyright (c) 2025, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import cint, flt
import requests
from frappe.utils import nowdate
from frappe.utils.background_jobs import enqueue
import urllib.parse
from mfis.mfis.doctype.loan_application_plus.loan_application_plus import LoanApplicationPlus
from mfis.loan.doctype.loan_charge.loan_charge import get_charges

from datetime import datetime
class LoanClosureTemp(Document):

    def on_submit(self):
        create_savings_transactions(self)
        create_loan_repayments(self)
        refund_deposit(self)
        loan = frappe.get_doc("Loan Application Plus", self.loan)
        process_loan_closure(loan)
        from mfis.clients import get_total_outstanding,close_loancycle_renew
        get_total_outstanding(loan.account_number) 
        close_loancycle_renew(self.loan)
        send_otp(self)

def savings_transaction(date, loan, amount, trans_type="1"):
    transaction_type = frappe.get_value("Saving Transaction Type", {"type_name": trans_type})
    try:
        saving_transaction = frappe.get_doc({
            'doctype': 'Saving Transaction',
            'account': loan.account_number,
            'transaction_type': transaction_type,
            'posting_date': date,
            'branch': loan.branch,
            'amount': amount,
            'client_account': loan.account_number,  # Ensure this field exists in the Saving Transaction doctype
            'reference': loan.name,
            'description': f'Loan Security for {loan.name} Closure',
            'is_parent': 1,
            'allow_charges': 0,
            'loan': loan
        })

        saving_transaction.insert()
        saving_transaction.submit()

    except Exception as e:
        frappe.log_error(f"Error in savings_transaction: {e}")

def send_otp(doc):
    phone_number = get_phone_number("Loan Application Plus", "mobile_contacts", filters={"name": doc.loan})
    client_name = get_phone_number("Loan Application Plus", "client_name", filters={"name": doc.loan})
    principal = get_phone_number("Loan Application Plus", "principal", filters={"name": doc.loan})
    phone_number_clean = urllib.parse.quote(phone_number.replace("-", ""))

    try:
        message = (
            f"Dear {client_name}, your loan account {doc.loan} has been closed as of {doc.created_on}. The total loan of UGX {principal:,.0f} has been fully repaid. Thank you for your prompt payments."
        )
        url = f"https://mortarbulksms.online/apisend_uwezo.php?number={phone_number_clean}&name={urllib.parse.quote(message)}"
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': 'Bearer 68o3IgTdNwAvm0BBGDVeklrdUoJKXDIzRWRpYzRVIP5MKr4CPkpfZJAjc38He1lDtDTGXIJy6BwLkO8x'
        }

        response = requests.get(url, headers=headers)
        response.raise_for_status()

        
    except requests.exceptions.RequestException as e:
        frappe.throw(f"Error sending OTP: {e}")
    except Exception as error:
        frappe.throw(f"An unexpected error occurred: {error}")

def create_savings_transactions(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    date = nowdate()
    amount_disbursed = doc.securitydeposit
    # frappe.msgprint(str(doc.securitydeposit))

    if 1:
        enqueue(
            method=savings_transaction(date, loan,  amount_disbursed),
            queue='long',
            timeout=300,
            now=False,
            job_name=None,
            event=None,
            is_async=True
        )

def create_loan_repayments(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    principal = 0
    interest_to_pay = 0
    interest = 0
    penalties = 0
    fees = 0
    balance = doc.balance

    interest_to_waive = 0

  

    transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Loan Closure"})

    transaction = frappe.get_doc({
        'doctype': 'Loan Transaction2',
        'loan': doc.loan,
        'transaction_type': transaction_type,
        'created_by': frappe.session.user,
        'amount': balance,
        'credit': balance,
        'reference': f'loan-closure-{doc.loan}',
        'description': f'Loan {doc.loan} closure',
        'created_on': doc.created_on,
        'status': 'Approved',
        'payment_method': "Savings Account",
        'principal_repaid_derived': balance,
        'interest_repaid_derived': balance,
        'fees_repaid_derived': fees,
        'penalties_repaid_derived': penalties
    })

    transaction.insert()
    transaction.submit()
    frappe.db.set_value("Loan Application Plus", doc.loan, "status", "Closed Loan")
    frappe.db.set_value("Loan Application Plus", doc.loan, "workflow_state", "Closed")

def refund_deposit(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    amount = doc.balance
    savings_transaction2(
        date=doc.created_on,
        loan=loan,
        loan2=doc,
        amount=amount,
    )

def savings_transaction2(date, loan, loan2, amount, trans_type="1"):
    transaction_type = frappe.get_value("Saving Transaction Type", {"type_name": trans_type})
    try:
        saving_transaction = frappe.get_doc({
            'doctype': 'Saving Transaction',
            'account': loan.account_number,
            'transaction_type': transaction_type,
            'posting_date': date,
            'branch': loan.branch,
            'amount': loan2.balance,
            'credit': loan2.balance,
            'client_account': loan.account_number,  # Ensure this field exists in the Saving Transaction doctype
            'reference': loan.name,
            'description': f'Loan Closure Repayment for {loan.name}',
            'is_parent': 1,
            'allow_charges': 0,
            'loan': loan.name
        })

        saving_transaction.insert()
        saving_transaction.submit()

    except Exception as e:
        frappe.log_error(f"Error in savings_transaction: {e}")
			
def process_loan_closure( loan):
     

    close_loan_account(loan)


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


def close_loan_account(loan):
    frappe.db.set_value("Loan Application Plus", loan.name, "status", "Closed Loan")
    frappe.db.set_value("Loan Application Plus", loan.name, "workflow_state", "Closed")