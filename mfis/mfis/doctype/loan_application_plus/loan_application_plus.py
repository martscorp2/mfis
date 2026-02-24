from frappe.model.document import Document
import frappe
from frappe.utils import nowdate
from frappe.utils import money_in_words, flt, today
from datetime import datetime
from mfis.loan.doctype.loan_charge.loan_charge import get_charges as get_loan_charges
import mfis.savings.doctype.saving_transaction.saving_transaction as saving_transaction
from mfis.messaging.doctype.message_log.message_log import send_message
from frappe.utils.background_jobs import enqueue
import requests
from mfis.clients import get_total_outstanding
import urllib.parse
from mfis.clients import send_message_to_clients_opening,get_security_deposit_amountc

class LoanApplicationPlus(Document):
    @property
    def days_in_arrears(self):
        return frappe.db.count("Loan Repayment Schedules", {
            "loan": self.name,
            "total_due": [">", 0],
            "due_date": ["<", today()]
        })

    def validate(self):
        if self.clients:
            existing = frappe.db.exists(
                "Loan Application Plus",
                {
                    "clients": self.clients,
                    "workflow_state": "Register",
                    "name": ["!=", self.name],  # exclude current doc if updating
                },
            )
            if existing:
                frappe.throw(
                    f"Client {self.clients} already has a Loan Application in 'Register' state ({existing}). "
                    "You cannot create another one until it progresses."
                )



    def on_submit(self):

        ff=0
        # Perform actions when the document is saved
       

    def on_save(self):
        try:
            # Try to run the charges logic
          
            # If run_charges() is successful, proceed to save
            print("Charges processed successfully. Proceeding to save the record.")
            # self.save_to_doc_type()  # Save to your document or record type here.
            
        except Exception as e:
            # If something goes wrong, cancel the save operation
            print(f"Error occurred: {e}. Cancelling save operation.")
            
            # Equivalent of `e.cancel` - No further action will be taken to save
            return  # This will exit the method, preventing any saving

        # Save happens here only if no exception occurred

            

    def after_insert(self):
        ff=0
        self.run_charges2()
  


    def autoname(self):
        if self.external_number:
            self.name = str(self.external_number)

    def validate_loan_application(self):
        doc = self

        if doc:
            ff=1
        else:
            frappe.throw('Invalid loan application')

    def validate_amount(self):
        doc = self
        if not doc:
            frappe.throw("Invalid Loan Application")

    def get_repayment_frequency(self):
        if self.get('repayment_frequency', None) is None:
            return frappe.db.get_value('Loan Product', self.get('loan_type'), 'repayment_frequency')

        else:
            return self.get('repayment_frequency')

    def get_repayment_frequency_type(self):
        if self.get('repayment_frequency_type', None) is None:
            return frappe.db.get_value('Loan Product', self.get('loan_type'), 'repayment_frequency_type')
        else:
            return frappe.db.get_value('Loan Product', self.get('loan_type'), 'repayment_frequency_type')

    def get_security_deposit(self):
        security = 0

        amount, charges = self.get_disbursement_total_charges(refundable=1)

        security = (float(amount) / float(self.principal)) * 100

        return security

    def get_interest_per(self):
        if self.get('interest_per', None):
            return self.get('interest_per')
        else:
            return frappe.db.get_value("Loan Product", self.loan_type, "interest_per")

    def get_security_deposit_amount(self):
        amount, charges = self.get_disbursement_total_charges(refundable=1)

        return f'{amount:,}'

    def get_client_address(self):
        client = frappe.get_doc("Client", self.client)

        client_address = ''
        if client:
            addresses = client.addresses

            for address in addresses:
                if address.address_type == 'Residential':
                    client_address = f'{address.address_line_1}, {address.city}, {address.district}, {address.division}'
                    break

        return client_address

    def get_client_id_details(self):
        client = frappe.get_doc("Client", self.client)

        id_type = ''
        id_number = ''

        if client:
            ids = client.identifiers

            if len(ids) > 0:
                for identity in ids:
                    if identity.is_primary == 1:
                        id_type = identity.document_type
                        id_number = identity.id_number
                        break
                    else:
                        id_type = identity.document_type
                        id_number = identity.id_number
                        break

        return id_type, id_number

    def get_amount_in_words(self):
        currency = frappe.db.get_value("Company", self.company, "default_currency")
        return money_in_words(self.principal, currency)

    def get_grace_period(self):
        loan_product = frappe.get_doc("Loan Product", self.loan_type)

        if loan_product:
            return loan_product.grace_on_principal_payment

        else:
            return 7

    def validate_loan_application_payment(self):
        r=0
                    
    def run_charges(self):

        from mfis.clients import get_total_outstanding
        # getbalancer = get_total_outstanding(self.account_number)
        getbalancer=0

        loan_product = frappe.get_doc("Loan Product", self.loan_type)
        if not loan_product:
            frappe.throw(f"Loan Product {self.pr} not found.")

        # Iterate through loan charges and process based on status
        for charge in loan_product.product_charges:
            # frappe.throw(charge.active +"----"+self.workflow_state)
            if charge.active and self.principal > 0:
           
                charger = frappe.get_doc("Charge", charge.charge)
                am = charger.amount
                if charger.charge_calculation_type == "Percentage":
                    am = (charger.max_cap / 100) * self.principal
                
                if self.workflow_state == "Branch Manager Approval" or self.workflow_state == "Verify Loan":

                    date = nowdate()

                    # coa_account_debit = frappe.get_doc("Account", charger.account)
                    # debit_entry = frappe.get_doc({
                    #         'doctype': 'General Ledger II',
                    #         'account': charger.account,
                    #         'label_for_report': coa_account_debit.name,  # Ensure this is a string
                    #         'transaction_type': 1,
                    #         'transaction_type_name': charger.charge_name,
                    #         'posting_date': datetime.now().date(),
                    #         'company': self.company,
                    #         'branch': self.branch,
                    #         'amount': am,
                    #         'credit': am,
                    #         'debit': 0,
                    #         'main_parent': "Income",
                    #         'sub_parent': "Income",
                    #         'category': coa_account_debit.name,
                    #         'savings_account': self.clients,
                    #         'loan':self.name
                    #     })
                    # debit_entry.insert()
                    # debit_entry.submit()

                    # savings_accout = frappe.get_doc("Savings Account", {"name": self.clients})
                    # saving_product = frappe.get_doc("Saving Product", {"name": savings_accout.saving_product})
                    # coa_account_name2 = frappe.get_doc("Account", {"name": saving_product.customer_balance_account})
                    # saving_transactionr2 = frappe.get_doc({
                    #         'doctype': 'General Ledger II',
                    #         'account': saving_product.customer_balance_account,
                    #         'label_for_report': coa_account_name2,
                    #         'transaction_type': 1,
                    #         'transaction_type_name': charger.charge_name,
                    #         'posting_date': datetime.now().date(),
                    #         'company': self.company,
                    #         'branch': self.branch,
                    #         'amount': am,
                    #         'credit': 0,
                    #         'debit': am,
                    #         'main_parent': "Liabilities",
                    #         'sub_parent': "Balances On Customer Account",
                    #         'category': coa_account_name2,
                    #         'savings_account': self.clients,
                    #         'loan':self.name
                    #     })
                    # saving_transactionr2.insert()
                    # saving_transactionr2.submit()

                    enqueue(
                        method=savings_transaction2(date, self, am, charger.charge_name),
                        queue='long',
                        timeout=300,
                        now=False,
                        job_name=None,
                        event=None,
                        is_async=True
                    )
                else:
                    # frappe.throw(f"Failed to charge <span style='color:blue;'>{charger.charge_name}</span> <br>due to <span style='color:red;'>insufficient</span> balance.<br> Amount required : <span style='color:red;'>{(am):,}</span> <br> Account Balance : <span style='color:red;'>{getbalancer:,}</span>")
                    return
                    





        # get_total_outstanding(self.account_number)

    from mfis.clients import get_total_outstanding
    def run_charges2(self):
        getbalancer = get_total_outstanding(self.account_number)
        
        charger = frappe.get_doc("Charge", "CH-0011")
        am = charger.amount

        charger2 = frappe.get_doc("Charge", "CH-0019")
        am2 = charger2.amount

        loan_product = frappe.get_doc("Loan Product", {"name": self.loan_type})
        if loan_product.name == "MFI Loan":
            am = 120000

        
       

        if getbalancer >= (am+am2):

            date = nowdate()
            saving_product = frappe.get_doc("Loan Product", {"name": self.loan_type})


            # coa_account_debit = frappe.get_doc("Account", saving_product.opening_fees_account)
            # debit_entry = frappe.get_doc({
            #         'doctype': 'General Ledger II',
            #         'account': saving_product.opening_fees_account,
            #         'label_for_report': coa_account_debit.name,  # Ensure this is a string
            #         'transaction_type': 1,
            #         'transaction_type_name': "Loan Application Fees",
            #         'posting_date': datetime.now().date(),
            #         'company': self.company,
            #         'branch': self.branch,
            #         'amount': am,
            #         'credit': am,
            #         'debit': 0,
            #         'main_parent': "Income",
            #         'sub_parent': "Income",
            #         'category': coa_account_debit.name,
            #         'savings_account': self.clients,
            #         'loan':self.name 
            #     })
            # debit_entry.insert()
            # debit_entry.submit()
                
            # savings_accout = frappe.get_doc("Savings Account", {"name": self.clients})
            # saving_product = frappe.get_doc("Saving Product", {"name": savings_accout.saving_product})
            # coa_account_name2 = frappe.get_doc("Account", {"name": saving_product.customer_balance_account})
            # saving_transactionr2 = frappe.get_doc({'doctype': 'General Ledger II','account': saving_product.customer_balance_account,'label_for_report': coa_account_name2,'transaction_type': 1,'transaction_type_name': "Loan Application Fees",'posting_date': datetime.now().date(),'company': self.company,'branch': self.branch, 'amount': am,'credit': 0,'debit': am, 'main_parent': "Liabilities",'sub_parent': "Balances On Customer Account",'category': coa_account_name2,'savings_account': self.clients, 'loan':self.name
            #                                 })
            # saving_transactionr2.insert()
            # saving_transactionr2.submit()

            enqueue(
                            method=savings_transaction2(date, self, am, charger.charge_name),
                            queue='long',
                            timeout=300,
                            now=False,
                            job_name=None,
                            event=None,
                            is_async=True
                    )

            receiver_sms = (
                f"Dear {self.client_name}, your loan  of {self.approved_principle:,.0f} UGX has been processed. Details: {self.client_name}-{self.account_number}."
            )

        
            coa_account_debit = frappe.get_doc("Account", loan_product.crb)

            if 1:

                date = nowdate()
            
                # debit_entry = frappe.get_doc({
                #         'doctype': 'General Ledger II',
                #         'account': charger2.account,
                #         'label_for_report': coa_account_debit.name,  # Ensure this is a string
                #         'transaction_type': 1,
                #         'transaction_type_name': "CRB Fees",
                #         'posting_date': datetime.now().date(),
                #         'company': self.company,
                #         'branch': self.branch,
                #         'amount': am2,
                #         'credit': am2,
                #         'debit': 0,
                #         'main_parent': "Income",
                #         'sub_parent': "Income",
                #         'category': coa_account_debit.name,
                #         'savings_account': self.clients,
                #         'loan':self.name 
                #     })
                # # debit_entry.insert()
                # # debit_entry.submit()
                    
                # savings_accout = frappe.get_doc("Savings Account", {"name": self.clients})
                # saving_product = frappe.get_doc("Saving Product", {"name": savings_accout.saving_product})
                # coa_account_name2 = frappe.get_doc("Account", {"name": saving_product.customer_balance_account})
                # saving_transactionr2 = frappe.get_doc({'doctype': 'General Ledger II','account': saving_product.customer_balance_account,'label_for_report': coa_account_name2,'transaction_type': 1,'transaction_type_name': "CRB Fees",'posting_date': datetime.now().date(),'company': self.company,'branch': self.branch, 'amount': am2,'credit': 0,'debit': am2, 'main_parent': "Liabilities",'sub_parent': "Balances On Customer Account",'category': coa_account_name2,'savings_account': self.clients, 'loan':self.name
                #                                 })
                # saving_transactionr2.insert()
                # saving_transactionr2.submit()

                enqueue(
                                method=savings_transaction2(date, self, am2, charger2.charge_name),
                                queue='long',
                                timeout=300,
                                now=False,
                                job_name=None,
                                event=None,
                                is_async=True
                        )

                receiver_sms = (
                    f"Dear {self.client_name}, your loan  of {self.approved_principle:,.0f} UGX has been processed. Details: {self.client_name}-{self.account_number}.Thnks 4 Choosing Uwezo" 
                )

                send_otp(self.mobile_contacts, receiver_sms)
            else:
                frappe.throw(f"Failed to charge <span style='color:blue;'>{charger2.charge_name}</span> due to <span style='color:red;'>insufficient</span> balance.")
                

            # send_otp(self.mobile_contacts, receiver_sms)
        else:
            frappe.throw(f"Failed to charge <span style='color:blue;'>Loan Application Fees and CRB Fees</span> <br>due to <span style='color:red;'>insufficient</span> balance.<br> Amount required : <span style='color:red;'>{(am + am):,}</span> <br> Account Balance : <span style='color:red;'>{getbalancer:,}</span>")

    


              




       


def send_otp(phone_number, message):
 
    try:
       
        phone_number_clean = urllib.parse.quote(phone_number.replace("-", ""))
        message_encoded = urllib.parse.quote(message)
        send_message_to_clients_opening(
            recipients=phone_number_clean,
            message=message
        )
        # url = f"https://mortarbulksms.online/apisend_uwezo.php?number={phone_number_clean}&name={message_encoded}"
        # # Set headers for the API request
        # headers = {
        #     'Content-Type': 'application/json',
        #     'Accept': 'application/json',
        #     'Authorization': 'Bearer 68o3IgTdNwAvm0BBGDVeklrdUoJKXDIzRWRpYzRVIP5MKr4CPkpfZJAjc38He1lDtDTGXIJy6BwLkO8x'
        # }

        # # Send the GET request to the SMS API
        # response = requests.get(url, headers=headers)
        # response.raise_for_status()  # Raise an HTTPError for bad responses


    except requests.exceptions.RequestException as e:
        frappe.throw(f"Error sending OTP: {e}")
    except Exception as error:
        frappe.throw(f"An unexpected error occurred while sending OTP: {error}")

def savings_transaction2(date, loan, amount, chargee, trans_type="1"):

    transaction_type = frappe.get_value("Saving Transaction Type", {"type_name": trans_type})
    chargerdata = frappe.get_doc("Loan Product", loan.loan_type)
    try:
        saving_transaction = frappe.get_doc({
            'doctype': 'Saving Transaction',
            'account': loan.account_number,
            'transaction_type': transaction_type,
            'posting_date': date,
            'branch': loan.branch,
            'amount': amount,
            'debit': amount,
            'client_name': loan.client_name,  # Ensure this field exists in the Saving Transaction doctype
            'reference': loan.name,
            'description': f'Loan Charge {chargee} for {loan.name}',
            'is_parent': 1,
            'allow_charges': 0,
            'loan': loan.name
        })

        saving_transaction.insert()
        saving_transaction.submit()

    except Exception as e:
        frappe.log_error(f"Error in savings_transaction: {e}")

    def get_approval_total_fees(self):
        amount = 0

        charges_amount, charges = get_loan_charges(loan_type=self.loan_type,
                                                   charge_time_type_name="Loan Approval",
                                                   transaction_amount=self.principal, branch=self.branch)

        amount += float(charges_amount)

        return amount, charges

    def get_disbursement_total_charges(self, refundable=0):
        amount = 0

        charges_amount, charges = get_loan_charges(loan_type=self.loan_type,
                                                   charge_time_type_name="Disbursement",
                                                   transaction_amount=self.principal,
                                                   branch=self.branch,
                                                   refundable=refundable
                                                   )

        amount += float(charges_amount)

        return amount, charges


def check_for_approval_fees(doc, method=None):
    old_doc = doc.get_doc_before_save()

    if old_doc and old_doc.status == 'Approved' and doc.status in ["Verified", "Pending"]:

        conditions = {"loan": doc.name}

        transactions_exits = frappe.db.exists("Saving Transaction", conditions)

        if transactions_exits:
            transactions_count = frappe.db.count("Saving Transaction", conditions)
            frappe.throw(f'Cant rollback approval.Loan has {transactions_count}. Delete them to rollback approval')

    if old_doc and old_doc.status in ["Verified", "Pending"] and doc.status == 'Approved':
        amount, charges = doc.get_approval_total_fees()

        apply_loan_charges(amount=amount, charges=charges, doc=doc, ref='approval')


def check_disbursement_charges(doc, method=None):
    old_doc = doc.get_doc_before_save()

    if old_doc and old_doc.status in ["Approved"] and doc.status == "Active":
        amount, charges = doc.get_disbursement_total_charges()

        apply_loan_charges(amount=amount, charges=charges, doc=doc, ref="disbursement")


def apply_loan_charges(amount, charges, doc, ref=None):
    if ref is None:
        ref = "approval"

    if amount > 0:
        savings_account = frappe.get_doc("Savings Account", doc.account_number)

        if savings_account is None:
            frappe.throw("Invalid account")

        if savings_account.actual_balance() < amount:
            frappe.throw("Insufficient Account balance")

        if len(charges) > 0:
            for charge in charges:
                saving_transaction.make_charge_transaction(
                    client_account=doc.account_number,
                    date=frappe.utils.now(),
                    branch=doc.branch,
                    amount=charge.get('amount'),
                    charge=charge.get('charge'),
                    reference=f'{doc.name}-{ref}',
                    charge_trans_type="Loan Charge",
                    loan=doc.name,
                    description=charge.get("charge_name")
                )


def notify_guarantors(doc, method=None):
    if doc.is_import == 0:
        old_doc = doc.get_doc_before_save()

        if doc.status == "Approved" and old_doc.status in ["Verified", "Pending"]:
            guarantors = frappe.db.get_list("Guarantors", filters={
                "parent": doc.name
            }, fields=["guarantor_name", "full_name", "phone_number", "email"])

            if len(guarantors) > 0:
                for guarantor in guarantors:
                    print(f"Sending message to: {guarantor.phone_number}")  # Debugging statement
                    send_message(
                        transaction=doc.name,
                        message_type="SMS",
                        message="Loan message",
                        phone_number=guarantor.phone_number,
                        client=guarantor.guarantor_name
                    )
                    print("Message sent") 


def validate_guarantors(doc, method=None):
    if doc.is_import == 0:
        guarantors = frappe.db.count("Guarantors", filters={
            "parent": doc.name
        })

def create_savings_transactions(doc, method=None):
    loan = frappe.get_doc("Loan Application Plus", doc.name)
    date = nowdate()
    amount_disbursed = doc.amount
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

def savings_transaction(date, loan, amount, trans_type="1"):
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        frappe.throw("Amount must be numeric")

    transaction_type = frappe.get_value("Saving Transaction Type", {"type_name": trans_type})
    total_outstanding = float(get_total_outstanding(loan.account_number))
    if 1:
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
                'description': f'Cash collateral for  {loan.name}',
                'is_parent': 1,
                'allow_charges': 0,
                'loan': loan.name
            })

            saving_transaction.insert()
            saving_transaction.submit()

        except Exception as e:
            frappe.log_error(f"Error in savings_transaction: {e}")
    else:
        frappe.msgprint("Savings Balance not enough to collect Cash collateral")

def update_loan_application(doc, method=None):
    if doc.is_import == 0:
        doc = frappe.get_doc('Loan Application Plus', doc.name)

        if doc:
          
            doc.save()
            get_security_deposit_amountc(doc.name,doc.principal)
            create_savings_transactions(doc)
            frappe.msgprint("Loan application completed successfully")

def update_loan_application_on_cancel(doc, method=None):
        frappe.msgprint("Loan application update")


@frappe.whitelist()
def undo_disbursement(**kwargs):
    loan = kwargs.get('loan')

    doc = frappe.get_doc("Loan Application Plus", loan)

    # TODO:add check for any repayments

    # delete all the repayment schedules
    frappe.db.delete("Loan  Repayment Schedules", {
        'loan': doc.name
    })
    # delete loan transactions
    # frappe.db.delete("Loan Transaction", {
    #     'loan': doc.name
    # })
    fields = ['name']
    loan_transactions = frappe.db.exists("Loan Transaction", {
        'loan': doc.name,
        'docstatus': 1
    })

    if loan_transactions:
        loan_transactions = frappe.get_list("Loan Transaction", filters={
            "loan": doc.name,
            'docstatus': 1
        })

        for trans in loan_transactions:
            transaction = frappe.get_doc("Loan Transaction", trans.name)
            transaction.cancel()

    # rollback deposit on saving account
    # rollback security deposit withdraw
    disbursement_conditions = {
        'loan': doc.name
        # 'docstatus': 1
    }
    saving_transactions = frappe.db.exists("Saving Transaction", disbursement_conditions)
    if saving_transactions:
        saving_transactions = frappe.get_list("Saving Transaction", disbursement_conditions)
        for saving_trans in saving_transactions:
            transaction = frappe.db.delete("Saving Transaction", saving_trans)

            # transaction.delete()

    # frappe.db.delete("Saving Transaction", {
    #     'reference': f'{doc.name}'
    # })
    # clear loan all repayment details on the loan
    undo_repayment_details(doc)

    # doc.status = 'Approved'
    doc.save()

    doc.reload()


def disburse_loan(disbursement, method=None):
    doc = frappe.get_doc('Loan Application Plus', disbursement.loan)

    payment_method = disbursement.payment_type

    date = disbursement.disbursement_date

    amount_disbursed = disbursement.disbursed_amount

    doc.disbursed_on = date

    # doc.expected_disbursement_date = date

    frequency_type = frappe.get_cached_value("Loan Product", doc.get('loan_type'), 'repayment_frequency_type')

    frequency_type_string = str(frequency_type).lower()

    # expected_first_payment = doc.expected_first_payment

    # if frequency_type_string == "days":
    #     expected_first_payment = frappe.utils.add_to_date(date, days=0)

    # elif frequency_type_string == "weeks":
    #     expected_first_payment = frappe.utils.add_to_date(date, weeks=1)

    # elif frequency_type_string == "months":
    #     expected_first_payment = frappe.utils.add_to_date(date, months=1)

    # doc.expected_first_payment = expected_first_payment

    doc.principal_disbursed_derived = float(amount_disbursed)

    doc.principal = float(amount_disbursed)

    doc.save()


def update_disbursement_details(transaction):
    loan = frappe.get_doc("Loan Application Plus", transaction.loan)

    transaction.principal_repaid_derived = loan.principal_disbursed_derived
    transaction.interest_repaid_derived = loan.interest_disbursed
    transaction.fees_repaid_derived = loan.fees_disbursed_derived
    transaction.penalties_repaid_derived = loan.penalties_disbursed_derived

    transaction.save()


def update_loan_payment(loan):
    data = frappe.db.sql(
        """
        SELECT 
        coalesce(sum(repayments.principal), 0) as principal,
        coalesce(sum(repayments.interest_due), 0) as interest,
        coalesce(sum(repayments.fees), 0) as fees,
        coalesce(sum(repayments.penalties), 0) as penalties,
        coalesce(sum(repayments.principal_repaid_derived), 0) as principal_paid,
        coalesce(sum(repayments.interest_repaid_derived), 0) as interest_paid,
        coalesce(sum(repayments.fees_repaid_derived), 0) as fees_paid,
        coalesce(sum(repayments.penalties_repaid_derived), 0) as penalties_paid,
        coalesce(sum(repayments.principal - repayments.principal_repaid_derived - repayments.principal_written_off_derived), 0) as principal_arrear, 
        coalesce(sum(repayments.interest_due - repayments.interest_repaid_derived - repayments.interest_written_off_derived - repayments.interest_waived_derived), 0) as interest_arrear, 
        coalesce(sum(repayments.fees - repayments.fees_repaid_derived - repayments.fees_written_off_derived - repayments.fees_waived_derived), 0) as fees_arrear, 
        coalesce(sum(repayments.penalties - repayments.penalties_repaid_derived - repayments.penalties_written_off_derived - repayments.penalties_waived_derived), 0) as penalties_arrear,
        coalesce(sum(repayments.interest_waived_derived), 0) as interest_waived,
        coalesce(sum(repayments.fees_waived_derived), 0) as fees_waived,
        coalesce(sum(repayments.penalties_waived_derived), 0) as penalties_waived,
        coalesce(sum(repayments.principal_written_off_derived), 0) as principal_written_off,
        coalesce(sum(repayments.interest_written_off_derived), 0) as interest_written_off,
        coalesce(sum(repayments.fees_written_off_derived), 0) as fees_written_off,
        coalesce(sum(repayments.penalties_written_off_derived), 0) as penalties_written_off
        FROM `tabLoan Application Plus` loans
        JOIN `tabLoan  Repayment Schedules` as repayments on repayments.loan = loans.name
        WHERE
            loans.name = %(loan)s
        GROUP BY loans.name
        """,
        {
            "loan": loan
        },
        as_dict=1
    )

    loan = frappe.get_doc("Loan Application Plus", loan)
    if data is None:
        return

    if data:
        if data[0]:
            loan.principal_outstanding_derived = data[0].get("principal_arrear")
            loan.interest_outstanding_derived = data[0].get("interest_arrear")
            loan.fees_outstanding_derived = data[0].get("fees_arrear")
            loan.penalties_outstanding_derived = data[0].get("penalties_arrear")
            # loan.total_outstanding_derived = loan.principal_outstanding_derived + loan.interest_outstanding_derived + loan.fees_outstanding_derived + loan.penalties_outstanding_derived

            loan.interest_disbursed = data[0].get('interest')
            loan.fees_disbursed_derived = data[0].get('fees')
            loan.penalties_disbursed_derived = data[0].get('penalties')
            loan.principal_disbursed_derived = data[0].get('principal')
            loan.total_disbursed_derived = float(loan.interest_disbursed) + float(loan.fees_disbursed_derived) + float(
                loan.penalties_disbursed_derived) + float(loan.principal_disbursed_derived)

            loan.principal_repaid_derived = data[0].get('principal_paid')
            loan.interest_repaid_derived = data[0].get('interest_paid')
            loan.fees_repaid_derived = data[0].get('fees_paid')
            loan.penalties_repaid_derived = data[0].get('penalties_paid')
            loan.total_repaid_derived = loan.principal_repaid_derived + loan.interest_repaid_derived + loan.fees_repaid_derived + loan.penalties_repaid_derived

            loan.interest_written_off_derived = data[0].get('interest_written_off')
            loan.fees_written_off_derived = data[0].get('fees_written_off')
            loan.penalties_written_off_derived = data[0].get('penalties_written_off')
            loan.principal_written_off_derived = data[0].get('principal_written_off')
            loan.total_written_off_derived = float(loan.interest_written_off_derived) + float(
                loan.fees_written_off_derived) + float(
                loan.penalties_written_off_derived) + float(loan.principal_written_off_derived)

            loan.interest_waived_derived = data[0].get('interest_waived')
            loan.fees_waived_derived = data[0].get('fees_waived')
            loan.penalties_waived_derived = data[0].get('penalties_waived')
            loan.total_waived_derived = float(loan.interest_waived_derived) + float(loan.fees_waived_derived) + float(
                loan.penalties_waived_derived)

            loan.save()


def undo_repayment_details(doc):
    doc.principal_disbursed_derived = 0

    doc.interest_disbursed = 0

    doc.expected_maturity_date = 0

    doc.fees_disbursed_derived = 0

    doc.principal_repaid_derived = 0
    doc.interest_repaid_derived = 0
    doc.fees_repaid_derived = 0
    doc.penalties_repaid_derived = 0
    doc.total_repaid_derived = 0

    doc.principal_outstanding_derived = 0
    doc.interest_outstanding_derived = 0
    doc.fees_outstanding_derived = 0
    doc.penalties_outstanding_derived = 0

    doc.total_disbursed_derived = 0

    doc.total_outstanding_derived = 0


def update_loan_repayment_details(loan):
    loan = frappe.get_doc("Loan Application Plus", loan)

    principal_repaid_derived, interest_repaid_derived, fees_repaid_derived, penalties_repaid_derived, total_repaid_derived = 0, 0, 0, 0, 0

    transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Repayment"})

    from mfis.loan.doctype.loan_transaction.loan_transaction import get_repayment_transactions

    transactions = frappe.db.get_list("Loan Transaction", filters={
        "loan": loan.name,
        "transaction_type": transaction_type,
        "status": 'Approved'
    },
                                      fields=['principal_repaid_derived', 'interest_repaid_derived',
                                              'fees_repaid_derived', 'penalties_repaid_derived'],
                                      order_by="created_on asc", )

    if len(transactions) > 0:
        for transaction in transactions:
            principal_repaid_derived += float(transaction.principal_repaid_derived)
            interest_repaid_derived += float(transaction.interest_repaid_derived)
            fees_repaid_derived += float(transaction.fees_repaid_derived)
            penalties_repaid_derived += float(transaction.penalties_repaid_derived)

    total_repaid_derived = principal_repaid_derived + interest_repaid_derived + fees_repaid_derived + penalties_repaid_derived

    loan.principal_repaid_derived = principal_repaid_derived
    loan.interest_repaid_derived = interest_repaid_derived
    loan.fees_repaid_derived = fees_repaid_derived
    loan.penalties_repaid_derived = penalties_repaid_derived
    loan.total_repaid_derived = total_repaid_derived

    loan.principal_outstanding_derived = loan.principal_disbursed_derived - principal_repaid_derived
    loan.interest_outstanding_derived = loan.interest_disbursed - interest_repaid_derived
    loan.fees_outstanding_derived = loan.fees_disbursed_derived - fees_repaid_derived
    loan.penalties_outstanding_derived = loan.penalties_disbursed_derived - penalties_repaid_derived
    # loan.total_outstanding_derived = loan.principal_outstanding_derived + loan.interest_outstanding_derived + loan.fees_outstanding_derived + loan.penalties_outstanding_derived

    loan.save()


@frappe.whitelist()
def change_officer(**kwargs):
    doc = frappe.get_doc("Loan Application Plus", kwargs.get('loan'))

    doc.credit_officer = kwargs.get('credit_officer')

    doc.save()


@frappe.whitelist()
def get_loan_balances(loan):
    # loan  = frappe.get_doc("Loan", "LOAN-2404233")

    data = frappe.db.sql(
        """
        SELECT 
        coalesce(sum(repayments.interest_repaid_derived), 0) as interest_paid,
        coalesce(sum(repayments.principal - repayments.principal_repaid_derived - repayments.principal_written_off_derived), 0) as principal_arrear, 
        coalesce(sum(repayments.interest_due - repayments.interest_repaid_derived - repayments.interest_written_off_derived - repayments.interest_waived_derived), 0) as interest_arrear, 
        coalesce(sum(repayments.fees - repayments.fees_repaid_derived - repayments.fees_written_off_derived - repayments.fees_waived_derived), 0) as fees_arrear, 
        coalesce(sum(repayments.penalties - repayments.penalties_repaid_derived - repayments.penalties_written_off_derived - repayments.penalties_waived_derived), 0) as penalties_arrear
        FROM `tabLoan Application Plus` loans
        JOIN `tabLoan  Repayment Schedules` as repayments on repayments.loan = loans.name
        WHERE
            loans.name = %(loan)s
        """,
        {
            "loan": loan
        },
        as_dict=1
    )

    arrears = {
        "principal_arrear": 0,
        "interest_arrear": 0,
        "fees_arrear": 0,
        "penalties_arrear": 0,
    }
    if data:
        if data[0]:
            arrears["principal_arrear"] = data[0].get("principal_arrear")
            arrears["interest_arrear"] = data[0].get("interest_arrear")
            arrears["fees_arrear"] = data[0].get("fees_arrear")
            arrears["penalties_arrear"] = data[0].get("penalties_arrear")

    return arrears


@frappe.whitelist()
def get_interest_balance_for_closure(loan):
    loan = frappe.get_doc("Loan Application Plus", loan)

    interest_to_pay = 0

    if loan:
        minimum_interest = get_min_interest(loan.name)

        interest_paid = loan.interest_repaid_derived
        interest_waived = loan.interest_waived_derived

        interest_paid += interest_waived

        if interest_paid <= minimum_interest:
            interest_to_pay = minimum_interest - interest_paid
        else:
            interest_arrears = loan.interest_outstanding_derived or 0
            interest_to_pay = get_single_interest_installment(loan.name) + interest_arrears
    return interest_to_pay


def get_min_interest(loan):
    min_interest_days = frappe.db.get_single_value("Loan Settings", "min_interest_days") or 30

    interest = 0

    data = frappe.db.sql("""
    SELECT interest
    FROM `tabLoan  Repayment Schedules` as schedules 
    WHERE  
    schedules.loan = %(loan)s
    LIMIT %(min_interest_days)s
    """, {
        "min_interest_days": min_interest_days,
        "loan": loan
    }, as_dict=True)

    if data:
        for x in data:
            interest += x.interest

    return flt(interest, precision=1)


def get_single_interest_installment(loan, date=None):
    interest = frappe.db.sql("""
    SELECT schedules.interest as interest
    FROM `tabLoan  Repayment Schedules` as schedules
    WHERE
    schedules.loan = %(loan)s
    and schedules.interest_due > 0
    LIMIT 1
    """, {
        "loan": loan
    }, as_dict=True)

    return interest[0].interest


@frappe.whitelist()
def get_balance_for_closure(loan):
    principal_arrear, fees_outstanding_derived, penalties_outstanding_derived, total_waived_derived = frappe.db.get_value(
        "Loan Application Plus", loan, ['principal_outstanding_derived', 'fees_outstanding_derived', 'penalties_outstanding_derived',
                       'total_waived_derived'])

    interest_to_pay = get_interest_balance_for_closure(loan)

    balance = 0

    balance += principal_arrear + interest_to_pay

    balance += fees_outstanding_derived

    balance += penalties_outstanding_derived

    return balance


def auto_disburse(doc, method=None):
    if doc.is_import == 1 :
        disbursement = frappe.get_doc({
            "doctype": "Loan Disbursement",
            "loan": doc.name,
            "payment_type": "Cash",
            "disbursement_date": doc.expected_disbursement_date,
            "disbursed_amount": doc.principal
        })

        disbursement.insert(ignore_permissions=True)
        disbursement.submit()
