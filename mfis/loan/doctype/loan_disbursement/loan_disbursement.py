# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe
# import frappe
import requests
import urllib.parse
from datetime import datetime
from frappe.model.document import Document
from mfis.loan import loan_calculator
from mfis.mfis.doctype.loan_application_plus.loan_application_plus import disburse_loan, undo_disbursement, update_loan_payment
from frappe.utils.background_jobs import enqueue
from mfis.clients import send_message_to_clients_opening

class LoanDisbursement(Document):
    def validate(self):
        self.update({'disbursed_by': frappe.session.user})
        self.validate_company()
        self.validate_loan()

    def validate_company(self):
        if self.get('company', None) is None:
            company = frappe.get_cached_value("Loan Application Plus", self.get('loan'), "company")
            if company is None:
                frappe.throw('Company is required')

            self.update({'company', company})

    def validate_loan(self):
        loan = frappe.get_doc("Loan Application Plus", self.get('loan'))

        if not loan:
            frappe.throw("Loan doesnt exist")



    def on_submit(self):
        loan = frappe.get_doc("Loan Application Plus", self.loan)
        vault_amount  = get_vault(loan.branch)
     
       
        if vault_amount >= self.disbursed_amount:
            disburse_loan(self)
            create_loan_transactions(self)
            create_savings_transactions(self)
            client_name = frappe.get_cached_value("Loan Application Plus", self.get('loan'), "client_name")
            principal = frappe.get_cached_value("Loan Application Plus", self.get('loan'), "principal")
            loan_tenure = frappe.get_cached_value("Loan Application Plus", self.get('loan'), "loan_tenure")
            loan_tenure = frappe.get_cached_value("Loan Application Plus", self.get('loan'), "loan_interest")
            mobile_contacts = frappe.get_cached_value("Loan Application Plus", self.get('loan'), "mobile_contacts")
            loan_portfolio = frappe.get_cached_value("Loan Application Plus", self.get('loan'), "loan_portfolio") 
            posting_date = frappe.get_cached_value("Loan Application Plus", self.get('loan'), "creation") 
            from mfis.clients import get_total_outstanding,getloan_cycle_running
            get_total_outstanding(loan.account_number)
            getloan_cycle_running(self.loan)
            send_otp(mobile_contacts, client_name, principal, loan_portfolio, posting_date, client_name)
            frappe.msgprint(f"Loan {self.loan} disbursement completed successfully")
        else:
            frappe.throw(f"Failed to disburse Loan Due to <span style='color:red;'> Insufficient Balance on</span> <span style='color:red;'>Loan Fund</span> <br> Amount to disburse : <span style='color:green;'>{(self.disbursed_amount):,}</span> <br> Loan Fund : <span style='color:red;'>{vault_amount:,}</span>")


    def on_cancel(self):
        ff=0

def get_vault(br):
    branch = frappe.get_doc("Branch", br)
    accounter = frappe.get_doc("Account", branch.loan_fund_account)

    # Execute the SQL query to fetch the sum of debits and credits from the General Ledger II table
    data = frappe.db.sql("""
        SELECT 
            COALESCE(SUM(debit), 0) as total_debit, 
            COALESCE(SUM(credit), 0) as total_credit
        FROM `tabGeneral Ledger II`
        WHERE category = %(system_vault)s and flagged = 0
        LIMIT 1
    """, {"system_vault": accounter.name}, as_dict=True)
    
    # Extract the totals
    total_debit = data[0]["total_debit"] if data else 0
    total_credit = data[0]["total_credit"] if data else 0
    
    # Calculate total balance
    total_balance = total_debit - total_credit
    # frappe.throw(str(total_balance))
    return total_balance

        

    


def send_otp(numbers_string, namaa, amounter, agent, dater, cc):
    phone_number_clean = urllib.parse.quote(numbers_string.replace("-", ""))
    try:
        message = (
            f"Dear {cc}, Loan approved for UGX {amounter:,.0f} By: {agent}. Thnks 4 Choosing Uwezo."
        )
        send_message_to_clients_opening(
            recipients=phone_number_clean,
            message=message
        )
        # url = f"https://mortarbulksms.online/apisend_uwezo.php?number={phone_number_clean}&name={urllib.parse.quote(message)}"
        # headers = {
        #     'Content-Type': 'application/json',
        #     'Accept': 'application/json',
        #     'Authorization': 'Bearer 68o3IgTdNwAvm0BBGDVeklrdUoJKXDIzRWRpYzRVIP5MKr4CPkpfZJAjc38He1lDtDTGXIJy6BwLkO8x'
        # }

        # response = requests.get(url, headers=headers)
        # response.raise_for_status()  # Raise an exception for HTTP errors

        # response_data = response.json()

        # return {
        #     'otp': response_data.get('otp'),
        #     'message': response_data.get('message')
        # }
    except Exception as error:
      dd=""

def create_loan_schedules(doc, method=None):

    loan = frappe.get_doc("Loan Application Plus", doc.loan)

    enqueue(
        method=save_repayment_schedules(loan),
        queue='long',
        timeout=300,
        now=False,
        event=None,
        job_name=None,
        is_async=True
    )


def create_loan_transactions(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    date = doc.disbursement_date
    payment_method = doc.get('payment_type', 'Cash')
    amount_disbursed = doc.disbursed_amount
    enqueue(
        method=savings_transaction2(date, loan, amount_disbursed),
        queue='long',
        timeout=300,
        now=False,
        job_name=None,
        event=None,
        is_async=True
    )

    enqueue(
        method=apply_interest_transaction(date, loan, payment_method),
        queue="long",
        timeout=300,
        now=False,
        job_name=None,
        event=None,
        is_async=True
    )


def disbursement_transaction(date, loan, payment_method, amount_disbursed):
    transaction_type = frappe.get_value("Saving Transaction Type", {"type_name": "4"})
    frappe.throw(transaction_type.type_name)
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
            'description': f'Loan Disbursment for {loan.name}',
            'is_parent': 1,
            'allow_charges': 0,
            'loan': loan.name
        })

        saving_transaction.insert()
        saving_transaction.submit()

    except Exception as e:
        frappe.log_error(f"Error in savings_transaction: {e}")


def apply_interest_transaction(date, loan, payment_method):
    lont = loan.loan_tenure
    dailyRate = ((loan.loan_interest+loan.collection_fees) / 100) / 30  # Calculate daily interest rate
    loan_iter = round((dailyRate * loan.principal * lont),2)  # Calculate daily interest amount
    if loan.payment_intervals == "Weeks":
        loan_iter = round((dailyRate * loan.principal * (lont*7)),2)
    elif loan.payment_intervals == "Months":
        loan_iter = round((dailyRate * loan.principal * (lont*30)),2)
   
    try:
        transaction_type = frappe.get_value("Loan Transaction Type", {"type_name": "Apply Interest"})
        loan_transaction = frappe.get_doc({
            'doctype': 'Loan Transaction2',
            'client_account': loan.account_number,
            'account': loan.account_number,
            'transaction_type': transaction_type,
            'created_on': date,
            'branch': loan.branch,
            'amount': loan_iter,
            'debit': loan_iter,
            'client_account': loan.account_number,  # Ensure this field exists in the Saving Transaction doctype
            'reference': loan.name,
            'description': f'Loan {loan.name} Loan transaction',
            'loan': loan.name
        })
        loan_transaction.insert()
        loan_transaction.submit()

    except Exception as e:
        # Log the error with a more descriptive message
        frappe.log_error(f"Error in Loan Transaction2 for loan {loan.name} on {date}: {e}")

    


def save_repayment_schedules(loan):
    if loan:
        schedules, loan_details = loan_calculator.calculate_schedule(loan.name, 'loan')
        

        frappe.db.delete("Loan  Repayment Schedules", {
            'loan': loan.name
        })

        expected_maturity_date = loan_details['maturity_date']

        for schedule in schedules:
            repayment_schedule = frappe.get_doc({
                'doctype': 'Loan  Repayment Schedules',
                'loan': loan.name,
                'from_date': schedule.get('from_date'),
                'due_date': schedule.get('due_date'),
                'fees': schedule.get('fees'),
                'interest': schedule.get('interest'),
                'interest_due': schedule.get('interest_due'),
                'principal': schedule.get('principal'),
                # 'principal_due': schedule.get('principal_due'),
                'total_due': schedule.get('total_due'),
                'balance': schedule.get('balance'),
                'branch': loan.branch
            })

            repayment_schedule.insert()

        # frappe.db.set_value("Loan Application Plus", loan.name, 'expected_maturity_date', expected_maturity_date)

        update_loan_payment(loan.name)


def create_savings_transactions(doc, method=None):
    self = doc
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    branch_now = frappe.get_doc("Branch", loan.branch)
    savings_product = frappe.get_doc("Loan Product", loan.loan_type)
    principle_outstanding_account = savings_product.principle_outstanding_account
    savings_account_id = loan.clients
    system_vault = branch_now.system_vault
    loan_fund_account = branch_now.loan_fund_account
    amount_disbursed = doc.disbursed_amount
    date = doc.disbursement_date

    coa_account_name3 = frappe.get_doc("Account", {"name": loan_fund_account})
    # saving_transactionr = frappe.get_doc({'doctype': 'General Ledger II','account': loan_fund_account,'label_for_report': coa_account_name3,'transaction_type': 1,'transaction_type_name': "Loan disbursment",'posting_date': datetime.now().date(),'company': loan.company,'branch': loan.branch, 'amount': amount_disbursed,'credit': 0,'debit': amount_disbursed, 'main_parent': "Assets",'sub_parent': "Bank Loans",'category': coa_account_name3,'savings_account': savings_account_id, 'loan': self.loan})
    # saving_transactionr.insert()
    # saving_transactionr.submit()

    coa_account_name2 = frappe.get_doc("Account", {"name": system_vault})
    # saving_transactionr2 = frappe.get_doc({'doctype': 'General Ledger II','account': system_vault,'label_for_report': coa_account_name2,'transaction_type': 1,'transaction_type_name': "Loan disbursment",'posting_date': datetime.now().date(),'company': loan.company,'branch': loan.branch, 'amount': amount_disbursed,'credit': amount_disbursed,'debit': 0, 'main_parent': "Assets",'sub_parent': "Bank Loans",'category': coa_account_name2,'savings_account': savings_account_id, 'loan': self.loan})
    # saving_transactionr2.insert()
    # saving_transactionr2.submit()

    coa_account_name3 = frappe.get_doc("Account", {"name": principle_outstanding_account})
    saving_transactionr = frappe.get_doc({'doctype': 'General Ledger II','account': loan_fund_account,'label_for_report': coa_account_name3,'transaction_type': 1,'transaction_type_name': "Loan disbursment",'posting_date': datetime.now().date(),'company': loan.company,'branch': loan.branch, 'amount': amount_disbursed,'credit': 0,'debit': amount_disbursed, 'main_parent': "Assets",'sub_parent': "Receivable",'category': coa_account_name3,'savings_account': savings_account_id, 'loan': self.loan})
    saving_transactionr.insert()
    saving_transactionr.submit()

    coa_account_name3 = frappe.get_doc("Account", {"name": loan_fund_account})
    saving_transactionr = frappe.get_doc({'doctype': 'General Ledger II','account': loan_fund_account,'label_for_report': coa_account_name3,'transaction_type': 1,'transaction_type_name': "Loan disbursment",'posting_date': datetime.now().date(),'company': loan.company,'branch': loan.branch, 'amount': amount_disbursed,'credit': amount_disbursed,'debit': 0, 'main_parent': "Assets",'sub_parent': "Bank",'category': coa_account_name3.name,'savings_account': savings_account_id, 'loan': self.loan})
    saving_transactionr.insert()
    saving_transactionr.submit()

    savings_accout = frappe.get_doc("Savings Account", {"name": savings_account_id})
    saving_product = frappe.get_doc("Saving Product", {"name": savings_accout.saving_product})
    coa_account_name2 = frappe.get_doc("Account", {"name": saving_product.customer_balance_account})
    saving_transactionr2 = frappe.get_doc({'doctype': 'General Ledger II','account': saving_product.customer_balance_account,'label_for_report': coa_account_name2,'transaction_type': 1,'transaction_type_name': "Loan disbursment",'posting_date': datetime.now().date(),'company': doc.company,'branch': doc.branch, 'amount': amount_disbursed,'credit': amount_disbursed,'debit': 0, 'main_parent': "Liabilities",'sub_parent': "Balances On Customer Account",'category': coa_account_name2,'savings_account': savings_account_id , 'loan': self.loan
                                    })
    saving_transactionr2.insert()
    saving_transactionr2.submit()


    coa_account_name2 = frappe.get_doc("Account", {"name": system_vault})
    saving_transactionr2 = frappe.get_doc({'doctype': 'General Ledger II','account': system_vault,'label_for_report': coa_account_name2,'transaction_type': 1,'transaction_type_name': "Loan disbursment",'posting_date': datetime.now().date(),'company': loan.company,'branch': loan.branch, 'amount': amount_disbursed,'credit': 0,'debit': amount_disbursed, 'main_parent': "Assets",'sub_parent': "Cash",'category': coa_account_name2.name,'savings_account': savings_account_id, 'loan': self.loan})
    saving_transactionr2.insert()
    saving_transactionr2.submit()
     

   
    if loan.is_import == 0:
        enqueue(
            method=savings_transaction(date, loan, amount_disbursed),
            queue='long',
            timeout=300,
            now=False,
            job_name=None,
            event=None,
            is_async=True
        )

    if loan.is_cash_loan:
        enqueue(
            method=savings_transactioncash(date, loan, loan.loan_interest_expected),
            queue='long',
            timeout=300,
            now=False,
            job_name=None,
            event=None,
            is_async=True
        )


def savings_transactioncash(date, loan, amount, trans_type="1"):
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
            'description': f'Interest-Loan Disbursment for {loan.name}',
            'is_parent': 1,
            'allow_charges': 0,
            'loan': loan
        })

        saving_transaction.insert()
        saving_transaction.submit()

    except Exception as e:
        frappe.log_error(f"Error in savings_transaction: {e}")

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
            'description': f'Loan Disbursment for {loan.name}',
            'is_parent': 1,
            'allow_charges': 0,
            'loan': loan
        })

        saving_transaction.insert()
        saving_transaction.submit()

    except Exception as e:
        frappe.log_error(f"Error in savings_transaction: {e}")

def savings_transaction2(date, loan, amount, trans_type="1"):
    transaction_type = frappe.get_value("Loan Transaction Type", {"type_name": trans_type})
    try:
        transaction_type = frappe.get_value("Loan Transaction Type", {"type_name": "1"})
        loan_transaction = frappe.get_doc({
            'doctype': 'Loan Transaction2',
            'client_account': loan.account_number,
            'account': loan.account_number,
            'transaction_type': transaction_type,
            'created_on': date,
            'branch': loan.branch,
            'amount': amount,
            'debit': amount,
            'client_account': loan.account_number,  # Ensure this field exists in the Saving Transaction doctype
            'reference': loan.name,
            'description': f'Loan {loan.name} Loan transaction',
            'loan': loan.name
        })
        loan_transaction.insert()
        loan_transaction.submit()

    except Exception as e:
        # Log the error with a more descriptive message
        frappe.log_error(f"Error in savings_transaction2 for loan {loan.name} on {date}: {e}")

# Example usage:
# savings_transaction2("2024-06-21", loan_object, 1000, "Deposit")



