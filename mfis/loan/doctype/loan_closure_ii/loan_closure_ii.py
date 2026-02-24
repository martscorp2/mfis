import frappe
from frappe.model.document import Document
from frappe.utils import cint, flt
import requests
from frappe.utils import nowdate
from frappe.utils.background_jobs import enqueue
import urllib.parse
from mfis.mfis.doctype.loan_application_plus.loan_application_plus import LoanApplicationPlus
from mfis.loan.doctype.loan_charge.loan_charge import get_charges
from mfis.loan.doctype.loan_disbursement.loan_disbursement import savings_transaction
from datetime import datetime
from mfis.clients import send_message_to_clients_opening
class LoanClosureII(Document):

    def validate(self):
        self.validate_account_balance()

    def on_submit(self):
        create_savings_transactions(self)
        create_loan_repayments(self)
        refund_deposit(self)
        loan = frappe.get_doc("Loan Application Plus", self.loan)
        self.check_balance_sufficiency(loan)  # Check balance sufficiency
        self.process_loan_closure(loan)
        from mfis.clients import get_total_outstanding,close_loancycle_renew
        get_total_outstanding(loan.account_number) 
        close_loancycle_renew(self.loan)
        send_otp(self)

    def validate_account_balance(self):
        total_balance = cint(self.savings_balance) + cint(self.cash_collateral)
        if total_balance < cint(self.paid_amount):
            frappe.throw(
                f"Account balance {self.savings_balance} and Cash Collateral {self.cash_collateral} are insufficient to close this loan"
            )

    def check_balance_sufficiency(self, loan):
        total_outstanding = (
            cint(self.pro) + 
            cint(self.interest_in_arrears) + 
            (cint(self.penalties) - cint(self.penalties_waived))
        )
        total_available = cint(self.savings_balance) + cint(self.cash_collateral)

        if total_available < total_outstanding:
            frappe.throw(
                f"Insufficient balance to clear the loan. Required: {total_outstanding}, Available: {total_available}"
            )

    def process_loan_closure(self, loan):
        # Refund cash collateral
        self.refund_cash_collateral(loan)
        
        # Clear the loan balance
        self.clear_loan(loan)

        # Close loan account
        self.close_loan_account(loan)

    def create_transaction(self, accountr, transaction_type_name, amount, company, branch, category, loan_name, debit=0, credit=0):
        fff = category
        account_doc = frappe.get_doc("Account", category)
        account_doc3 = frappe.get_doc("Account", accountr)
        main_parent = account_doc.root_type

        # Determine main parent type for the account
        if main_parent == "Asset":
            main_parent = "Assets"
        elif main_parent == "Expense":
            main_parent = "Expenses"
        elif main_parent == "Liability":
            main_parent = "Liabilities"
        elif main_parent == "Equity":
            main_parent = "Equity"
        elif main_parent == "Income":
            main_parent = "Income"
        


        transaction = frappe.get_doc({
            'doctype': 'General Ledger II',
            'account': account_doc3,
            'transaction_type': 1,
            'transaction_type_name': transaction_type_name,
            'posting_date': nowdate(),
            'company': company,
            'branch': branch,
            'amount': amount,
            'debit': debit,
            'credit': credit,
            'main_parent': main_parent,
            'sub_parent': account_doc.account_type,
            'category': category,
            'loan': loan_name
        })

        transaction.insert()
        transaction.submit()

    
    def create_transaction2(self, accountr, transaction_type_name, amount, company, branch, category, loan_name, debit=0, credit=0, llp=None):
        fff = category
        account_doc = frappe.get_doc("Account", category)
        account_doc3 = frappe.get_doc("Account", accountr)
        main_parent = account_doc.root_type

        # Determine main parent type for the account
        if main_parent == "Asset":
            main_parent = "Assets"
        elif main_parent == "Expense":
            main_parent = "Expenses"
        elif main_parent == "Liability":
            main_parent = "Liabilities"
        elif main_parent == "Equity":
            main_parent = "Equity"
        elif main_parent == "Income":
            main_parent = "Income"
        


        transaction = frappe.get_doc({
            'doctype': 'General Ledger II',
            'account': account_doc3,
            'transaction_type': 1,
            'transaction_type_name': transaction_type_name,
            'posting_date': nowdate(),
            'company': company,
            'branch': branch,
            'amount': amount,
            'debit': debit,
            'credit': credit,
            'main_parent': llp,
            'sub_parent': "Balances On Customer Account",
            'category': category.name,
            'loan': loan_name
        })

        transaction.insert()
        transaction.submit()

    
    def create_transaction3(self, accountr, transaction_type_name, amount, company, branch, category, loan_name, debit=0, credit=0, llp=None, llp2=None):
        fff = category
        account_doc = frappe.get_doc("Account", category)
        account_doc3 = frappe.get_doc("Account", accountr)
        main_parent = account_doc.root_type

        # Determine main parent type for the account
        if main_parent == "Asset":
            main_parent = "Assets"
        elif main_parent == "Expense":
            main_parent = "Expenses"
        elif main_parent == "Liability":
            main_parent = "Liabilities"
        elif main_parent == "Equity":
            main_parent = "Equity"
        elif main_parent == "Income":
            main_parent = "Income"
        
        if llp ==1:
            main_parent = "Liabilities"
        


        transaction = frappe.get_doc({
            'doctype': 'General Ledger II',
            'account': account_doc3,
            'transaction_type': 1,
            'transaction_type_name': transaction_type_name,
            'posting_date': nowdate(),
            'company': company,
            'branch': branch,
            'amount': amount,
            'debit': debit,
            'credit': credit,
            'main_parent': llp,
            'sub_parent': llp2,
            'category': category,
            'loan': loan_name
        })

        transaction.insert()
        transaction.submit()
    
    def create_transaction4(self, accountr, transaction_type_name, amount, company, branch, category, loan_name, debit=0, credit=0):
        fff = category
        account_doc = frappe.get_doc("Account", category)
        account_doc3 = frappe.get_doc("Account", accountr)
        main_parent = account_doc.root_type

        # Determine main parent type for the account
        if main_parent == "Asset":
            main_parent = "Assets"
        elif main_parent == "Expense":
            main_parent = "Expenses"
        elif main_parent == "Liability":
            main_parent = "Liabilities"
        elif main_parent == "Equity":
            main_parent = "Equity"
        elif main_parent == "Income":
            main_parent = "Income"
        


        transaction = frappe.get_doc({
            'doctype': 'General Ledger II',
            'account': account_doc3,
            'transaction_type': 1,
            'transaction_type_name': transaction_type_name,
            'posting_date': nowdate(),
            'company': company,
            'branch': branch,
            'amount': amount,
            'debit': debit,
            'credit': credit,
            'main_parent': "Assets",
            'sub_parent': "Receivable",
            'category': category,
            'loan': loan_name
        })

        transaction.insert()
        transaction.submit()

    def refund_cash_collateral(self, loan):
        loan_product = frappe.get_doc("Loan Product", loan.loan_type)
        cash_collateral_account = frappe.get_doc("Account", loan_product.cash_collateral_account)
        savings_account = frappe.get_doc("Savings Account", loan.clients)
        sav_product = frappe.get_doc("Saving Product", savings_account.saving_product)
        customer_balance_account = frappe.get_doc("Account", sav_product.customer_balance_account)

        # Ensure sufficient funds for refund
        total_outstanding = (
            cint(self.pro) + 
            cint(self.interest_in_arrears) + 
            (cint(self.penalties) - cint(self.penalties_waived))
        )
        total_available = cint(self.savings_balance) + cint(self.cash_collateral)

        if total_available < total_outstanding:
            frappe.throw(
                f"Insufficient funds for refund. Required: {total_outstanding}, Available: {total_available}"
            )

        # (a) Refund cash collateral
        self.create_transaction3(
            accountr=cash_collateral_account,
            transaction_type_name="Cash Collateral Refund",
            amount=loan.amount,
            company=loan.company,
            branch=loan.branch,
            category=cash_collateral_account,
            loan_name=loan.name,
            debit=loan.amount,
            credit=0,
            llp="Liabilities",
            llp2="Payable"
        )

        # (b) Credit Customer Savings Account
        self.create_transaction3(
            accountr=customer_balance_account,
            transaction_type_name="Cash Collateral Refund",
            amount=loan.amount,
            company=loan.company,
            branch=loan.branch,
            category=customer_balance_account,
            loan_name=loan.name,
            debit=0,
            credit=loan.amount,
            llp="Liabilities",
            llp2="Balances On Customer Account"
        )

    def clear_loan(self, loan):
        totalpenaties = cint(self.penalties) - cint(self.penalties_waived)
        total_outstanding = self.paid_amount

        savings_account = frappe.get_doc("Savings Account", loan.clients)
        loan_product = frappe.get_doc("Loan Product", loan.loan_type)
        loan_account = frappe.get_doc("Account", loan_product.loan_account)

        sav_product = frappe.get_doc("Saving Product", savings_account.saving_product)
        customer_balance_account = frappe.get_doc("Account", sav_product.customer_balance_account)

        # (b) Dr. Customer savings and Cr. Loan account with total outstanding balance
        self.create_transaction3(
            accountr=customer_balance_account,
            transaction_type_name="Outstanding Total",
            amount=total_outstanding,
            company=loan.company,
            branch=loan.branch,
            category=customer_balance_account,
            loan_name=loan.name,
            debit=total_outstanding,
            credit=0 ,
            llp="Liabilities",
            llp2="Balances On Customer Account"
        )

        self.create_transaction2(
            accountr=loan_account,
            transaction_type_name="Outstanding Total",
            amount=total_outstanding,
            company=loan.company,
            branch=loan.branch,
            category=loan_account,
            loan_name=loan.name,
            debit=0,
            credit=total_outstanding,
            llp="Liabilities"
        )

        if totalpenaties > 0:
            self.dr_loan_cr_penalties(loan, totalpenaties)
            self.create_transaction(
                accountr=loan_account,
                transaction_type_name="Penalty Payment closure",
                amount=total_outstanding,
                company=loan.company,
                branch=loan.branch,
                category=loan_account,
                loan_name=loan.name,
                debit=totalpenaties,
                credit=0
            )

   

        # (d) Dr. Loan account Cr. Interest receivables
        self.create_transaction2(
            accountr=loan_account,
            transaction_type_name="Interest Payment closure",
            amount=self.interest_in_arreas,
            company=loan.company,
            branch=loan.branch,
            category=loan_account,
            loan_name=loan.name,
            debit=self.interest_in_arreas,
            credit=0,
            llp="Liabilities"
        )
        self.dr_loan_cr_interest_income(loan, self.interest_in_arreas)

        # (f) Dr. Loan account Cr. Principal outstanding
        self.create_transaction2(
            accountr=loan_account,
            transaction_type_name="Principal Total",
            amount=self.pro,
            company=loan.company,
            branch=loan.branch,
            category=loan_account,
            loan_name=loan.name,
            debit=self.pro,
            credit=0,
            llp="Liabilities"
        )
        self.dr_loan_cr_principal(loan, self.pro)

    def dr_loan_cr_penalties(self, loan, penalty_amount):
        penalty_amount = cint(penalty_amount)
        if penalty_amount > 0:
            loan_product = frappe.get_doc("Loan Product", loan.loan_type)
            penalties_account = loan_product.loan_penalty_account
            self.create_transaction(
                accountr=penalties_account,
                transaction_type_name="Penalty Payment closure",
                amount=penalty_amount,
                company=loan.company,
                branch=loan.branch,
                category=penalties_account,
                loan_name=loan.name,
                debit=0,
                credit=penalty_amount
            )

            
    def dr_loan_cr_interest_income(self, loan, interest_amount):
        
        if interest_amount > 0:
            loan_product = frappe.get_doc("Loan Product", loan.loan_type)
            interest_income_account = loan_product.loan_interest_account
            self.create_transaction(
                accountr=interest_income_account,
                transaction_type_name="Interest Income Payment",
                amount=interest_amount,
                company=loan.company,
                branch=loan.branch,
                category=interest_income_account,
                loan_name=loan.name,
                debit=0,
                credit=interest_amount
            )

    def dr_loan_cr_principal(self, loan, principal_amount):
       
        if principal_amount > 0:
            loan_product = frappe.get_doc("Loan Product", loan.loan_type)
            principal_account = loan_product.principle_outstanding_account
            pp = frappe.get_doc("Account", principal_account)
            self.create_transaction4(
                accountr=principal_account,
                transaction_type_name="Principal Payment",
                amount=principal_amount,
                company=loan.company,
                branch=loan.branch,
                category=pp,
                loan_name=loan.name,
                debit=0,
                credit=principal_amount
            )

    def close_loan_account(self, loan):
        frappe.db.set_value("Loan Application Plus", loan.name, "status", "Closed Loan")
        frappe.db.set_value("Loan Application Plus", loan.name, "workflow_state", "Closed")

def create_savings_transactions(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    date = nowdate()
    amount_disbursed = loan.amount


    if loan.is_import == 0:
        enqueue(
            method=savings_transaction(date, loan, doc, amount_disbursed),
            queue='long',
            timeout=300,
            now=False,
            job_name=None,
            event=None,
            is_async=True
        )

def savings_transaction(date, loan, loan2, amount, trans_type="1"):
    transaction_type = frappe.get_value("Saving Transaction Type", {"type_name": trans_type})
    try:
        saving_transaction = frappe.get_doc({
            'doctype': 'Saving Transaction',
            'account': loan.account_number,
            'transaction_type': transaction_type,
            'posting_date': date,
            'branch': loan.branch,
            'amount': amount,
            'credit': amount,
            'client_account': loan.account_number,  # Ensure this field exists in the Saving Transaction doctype
            'reference': loan.name,
            'description': f'Cash collateral Refund {loan.name}',
            'is_parent': 1,
            'allow_charges': 0,
            'loan': loan.name
        })

        saving_transaction.insert()
        saving_transaction.submit()



    except Exception as e:
        frappe.log_error(f"Error in savings_transaction: {e}")



def savings_transaction2(date, loan, loan2, amount, trans_type="1"):
    transaction_type = frappe.get_value("Saving Transaction Type", {"type_name": trans_type})
    try:
        saving_transaction = frappe.get_doc({
            'doctype': 'Saving Transaction',
            'account': loan.account_number,
            'transaction_type': transaction_type,
            'posting_date': date,
            'branch': loan.branch,
            'amount': loan2.paid_amount,
            'credit': loan2.paid_amount,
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


def send_otp(doc):
    phone_number = get_phone_number("Loan Application Plus", "mobile_contacts", filters={"name": doc.loan})
    client_name = get_phone_number("Loan Application Plus", "client_name", filters={"name": doc.loan})
    principal = get_phone_number("Loan Application Plus", "principal", filters={"name": doc.loan})
    phone_number_clean = urllib.parse.quote(phone_number.replace("-", ""))

    try:
        message = (
            f"Dear {client_name}, your loan account {doc.loan} has been closed as of {doc.created_on}. The total loan of UGX {principal:,.0f} has been fully repaid. Thank you for your prompt payments."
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
        # response.raise_for_status()

        
    except requests.exceptions.RequestException as e:
        frappe.throw(f"Error sending OTP: {e}")
    except Exception as error:
        frappe.throw(f"An unexpected error occurred: {error}")

def get_refundable_amount(loan):
    amount = 0

    approval_amount, charges = get_charges(
        loan_product=loan.loan_type, 
        charge_time_type_name="Loan Approval",
        transaction_amount=loan.principal, 
        refundable=1, 
        branch=loan.branch
    )
    amount += flt(approval_amount)

    disbursment_amount, charges = get_charges(
        loan_product=loan.loan_type, 
        charge_time_type_name="Disbursement",
        transaction_amount=loan.principal, 
        refundable=1,
        branch=loan.branch
    )
    amount += flt(disbursment_amount)

    return amount

def refund_deposit(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    amount = doc.cash_collateral
    savings_transaction2(
        date=doc.created_on,
        loan=loan,
        loan2=doc,
        amount=amount,
    )

def withdraw_balance(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    amount = doc.balance

    savings_transaction(
        date=doc.created_on,
        loan=loan,
        amount=amount,
        trans_type="Withdraw"
    )

def create_loan_repayments(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.loan)
    principal = doc.pro
    interest_to_pay = doc.interest_in_arreas
    interest = doc.interest_in_arreas
    penalties = (cint(doc.penalties) - cint(doc.penalties_waived))
    fees = 0
    balance = doc.paid_amount

    interest_to_waive = interest - interest_to_pay

  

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
        'principal_repaid_derived': principal,
        'interest_repaid_derived': interest_to_pay,
        'fees_repaid_derived': fees,
        'penalties_repaid_derived': penalties
    })

    transaction.insert()
    transaction.submit()

    frappe.db.set_value("Loan Application Plus", doc.loan, "status", "Closed Loan")
    frappe.db.set_value("Loan Application Plus", doc.loan, "workflow_state", "Closed")