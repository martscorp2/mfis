import frappe
from frappe.model.document import Document
from frappe.utils import cint, flt, nowdate
from frappe.utils.background_jobs import enqueue
from mfis.accounts.general_ledger import make_reverse_gl_entries, ClosedAccountingPeriod
import requests
from datetime import datetime
import urllib.parse
from mfis.savings.doctype.saving_transaction.saving_transaction import create_deposit_transaction,validate_accounting_period

class SavingsAccountTransfer(Document):
    def on_submit(self):
        validate_accounting_period(self)
        create_savings_transactions(self)
        make_gl_entries(self)

def make_gl_entries(self, gl_entries=None, from_repost=False):
        if self.docstatus == 2:
            make_reverse_gl_entries(voucher_type=self.doctype, voucher_no=self.name)

        self.ignore_linked_doctypes = (
            "GL Entry",
        )

def create_savings_transactions(doc, method=None):
    self=doc
    from_account = frappe.get_doc("Savings Account", doc.from_account)
    to_account = frappe.get_doc("Savings Account", doc.to_account)
    from_accountm = frappe.get_doc(from_account.client_type, from_account.client)
    to_accountm = frappe.get_doc( to_account.client_type, to_account.client)
    date = nowdate()
    amount_disbursed = doc.amount

    savings_accout = frappe.get_doc("Savings Account", {"name": from_account.name})
    saving_product = frappe.get_doc("Saving Product", {"name": savings_accout.saving_product})
    coa_account_name2 = frappe.get_doc("Account", {"name": saving_product.customer_balance_account})
    saving_transactionr2 = frappe.get_doc({'doctype': 'General Ledger II','account': saving_product.customer_balance_account,'label_for_report': coa_account_name2,'transaction_type': 1,'transaction_type_name': "Savings To Savings Transfer",'posting_date': datetime.now().date(),'company': doc.company,'branch': doc.branch, 'amount': doc.amount,'credit': 0,'debit': amount_disbursed, 'main_parent': "Liabilities",'sub_parent': "Balances On Customer Account",'category': coa_account_name2,'savings_account': from_account
                                    })
    saving_transactionr2.insert()
    saving_transactionr2.submit()

    savings_accout = frappe.get_doc("Savings Account", {"name": to_account.name})
    saving_product = frappe.get_doc("Saving Product", {"name": savings_accout.saving_product})
    coa_account_name2 = frappe.get_doc("Account", {"name": saving_product.customer_balance_account})
    saving_transactionr2 = frappe.get_doc({'doctype': 'General Ledger II','account': saving_product.customer_balance_account,'label_for_report': coa_account_name2,'transaction_type': 1,'transaction_type_name': "Savings To Savings Transfer",'posting_date': datetime.now().date(),'company': doc.company,'branch': doc.branch, 'amount': doc.amount,'credit': amount_disbursed,'debit': 0, 'main_parent': "Liabilities",'sub_parent': "Balances On Customer Account",'category': coa_account_name2,'savings_account': to_account
                                    })
    saving_transactionr2.insert()
    saving_transactionr2.submit()

    

    sender_sms = (
        f"Dear {from_account.client_name},\n\nWe have processed a transfer of UGX {amount_disbursed:,.0f} from your account to {to_account.client_name}-{to_account.name}. For details, use our app.\n\nThank you!"
    )

    receiver_sms = (
        f"Dear {to_account.client_name},\n\nYou have received UGX {amount_disbursed:,.0f} from {from_account.client_name}-{from_account.name}. For details, use our app.\n\nThank you!"
    )

    enqueue(
            method=savings_transaction(date, from_account, amount_disbursed,to_account),
            queue='long',
            timeout=300,
            now=False,
            job_name=None,
            event=None,
            is_async=True
        )
    from mfis.clients import get_total_outstanding
    get_total_outstanding(from_account.name)
    send_otp2(from_account, date, from_account.client_type, amount_disbursed, self.owner,sender_sms)

    enqueue(
            method=savings_transaction(date, to_account, amount_disbursed,from_account,"2"),
            queue='long',
            timeout=300,
            now=False,
            job_name=None,
            event=None,
            is_async=True
        )
    from mfis.clients import get_total_outstanding
    get_total_outstanding(to_account.name)
   
    send_otp2(to_account, date, to_account.client_type, amount_disbursed, self.owner, receiver_sms)

def savings_transaction(date, loan, amount, loan2, trans_tttyype="1", trans_type="13"):
    gg = "To"
    if trans_tttyype == "2":
        gg = "From"
    transaction_type = frappe.get_value("Saving Transaction Type", {"name": trans_type})
    try:
        saving_transaction = frappe.get_doc({
            'doctype': 'Saving Transaction',
            'account': loan.name,
            'transaction_type': transaction_type,
            'posting_date': date,
            'branch': loan.branch,
            'amount': amount,
            'credit': amount,
            'client_account': loan.name,  # Ensure this field exists in the Saving Transaction doctype
            'reference': loan.name,
            'description': f'Cash Transfer {gg} {loan2.client_name} {loan2.name}',
            'is_parent': 1,
            'allow_charges': 0
        })

        saving_transaction.insert()
        saving_transaction.submit()

    except Exception as e:
        frappe.log_error(f"Error in savings_transaction: {e}")

def get_phone_number(table, column, filters):
    try:
        query = f"SELECT {column} FROM `tab{table}` WHERE name = %s"
        result = frappe.db.sql(query, filters['name'], as_dict=True)
        if result and result[0].get(column):
            return result[0][column]
        else:
            frappe.throw(f"Client with name {filters['name']} not found")
    except Exception as e:
        frappe.throw(f"Error fetching phone number: {e}")

def send_otp2(account, posting_date, typer, amounter, agent, sender_sms):
    phone_number = get_phone_number(typer, "mobile", filters={"name": account.client})
    client_name = get_phone_number(typer, "full_name", filters={"name": account.client})
    send_sms_notification(client_name, account.saving_product_name, account.name, phone_number, posting_date, amounter, agent , sender_sms)
 
def send_sms_notification(client_name, account, account2,  phone_number, posting_date, amounter, agent, sender_sms):
    user = frappe.session.user
    ID = frappe.db.get_value('Employee', {'user': user}, 'name')
    bal = get_phone_number("Savings Account", "balance_derived", filters={"name": f"{account2}"})

    try:
        # Prepare the SMS message content
        message = (
            f"Deposit of UGX {amounter:,.0f} with Agent ID: {ID}. Bal UGX {bal:,.0f}. TID: --- Date: {posting_date}"
        )


        # Prepare the URL for the SMS API request
        url = f"https://mortarbulksms.online/apisend_uwezo.php?number={urllib.parse.quote(phone_number)}&name={urllib.parse.quote(sender_sms)}"

        # Set headers for the API request
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': 'Bearer 68o3IgTdNwAvm0BBGDVeklrdUoJKXDIzRWRpYzRVIP5MKr4CPkpfZJAjc38He1lDtDTGXIJy6BwLkO8x'
        }

        # Send the GET request to the SMS API
        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Raise an HTTPError for bad responses

    except requests.exceptions.RequestException as e:
        # Handle specific exceptions from the requests library
        frappe.throw(f"Error sending SMS: {e}")
    except Exception as error:
        # Handle any other unexpected errors
        frappe.throw(f"An unexpected error occurred: {error}")


def send_otp(phone_number, message):
    try:
        url = (f"https://mortarbulksms.online/apisend_uwezo.php?"
               f"number={urllib.parse.quote(str(phone_number))}&name={urllib.parse.quote(str(message))}")
        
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
        frappe.throw(f"An unexpected error occurred while sending OTP: {error}")
