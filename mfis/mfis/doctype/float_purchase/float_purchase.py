
import frappe
from frappe.model.document import Document
from mfis.banking.doctype.banking_account.banking_account import  update_overdraft
from frappe.query_builder.functions import _sum
from frappe.utils import nowdate
class FloatPurchase(Document):
    def validate(self):
        self.validate_company()
        if self.created_by is None:
            self.created_by = frappe.session.user

        if self.posting_date is None:
            self.posting_date = frappe.utils.now()

    def on_submit(self):
        loan = frappe.get_doc("Banking Account",self.from_account)        
        loan2 = frappe.get_doc("Banking Account",self.account_name)
      
        credit_account = frappe.get_doc("Account", loan.chart_of_account)
        debit_account = frappe.get_doc("Account", loan2.chart_of_account)

        main_parent = credit_account.root_type
        main_parent = self.get_main_parent(main_parent)
            
        transaction = frappe.get_doc({
                'doctype': 'General Ledger II',
                'account': credit_account,
                'transaction_type': 1,
                'transaction_type_name': "Float Purchase",
                'posting_date': nowdate(),
                'company': loan.company,
                'branch': loan.branch,
                'amount': self.amount,
                'debit': 0,
                'credit': self.amount,
                'main_parent': main_parent,
                'sub_parent': credit_account.account_type,
                'category': credit_account.name
            })
        transaction.insert()
        transaction.submit()

        main_parent = debit_account.root_type
        main_parent = self.get_main_parent(main_parent)
        transaction = frappe.get_doc({
                'doctype': 'General Ledger II',
                'account': debit_account,
                'transaction_type': 1,
                'transaction_type_name': "Float Purchase ",
                'posting_date': nowdate(),
                'company': loan2.company,
                'branch': loan2.branch,
                'amount': self.amount,
                'debit': self.amount,
                'credit': 0,
                'main_parent': main_parent,
                'sub_parent': "Cash & Cash Equivalents",
                'category': debit_account
            })
        transaction.insert()
        transaction.submit()

        update_account_balance(self)
        update_overdraft_value(self)

    def get_main_parent(self, root_type):
        # Helper function to determine the main parent category
        return {
            "Asset": "Assets",
            "Expense": "Expenses",
            "Liability": "Liabilities",
            "Income": "Income",
            "Equity": "Equity"
        }.get(root_type, root_type)



    def validate_company(self):
        if self.get('company', None) is None:
            company = frappe.get_cached_value("Branch", self.get('branch'), "company") or None

            if company is None:
                frappe.throw("Company is mandatory")

            self.update({"company": company})


def update_account_balance(doc, method=None):
    from frappe.query_builder.functions import _sum

    total_deposits_derived = _sum("Float Purchase", "amount", filters={
        "docstatus": 1,
        "account_name": doc.account_name
    })

    total_withdrawals_derived = _sum("Float Sell", "amount", filters={
        "docstatus": 1,
        "from_account": doc.account_name
    })

    balance = total_deposits_derived - total_withdrawals_derived

    frappe.db.set_value("Banking Account", doc.account_name, {
        'withdraws_derived': total_withdrawals_derived,
        'deposits_derived': total_deposits_derived,
        'balance_derived': balance
    })

    total_deposits_derived2 = _sum("Float Sell", "amount", filters={
        "docstatus": 1,
        "account_name": doc.from_account
    })

    total_withdrawals_derived2 = _sum("Float Purchase", "amount", filters={
        "docstatus": 1,
        "from_account": doc.from_account
    })

    balance2 = total_deposits_derived2 - total_withdrawals_derived2  # Proper indentation here

    frappe.db.set_value("Banking Account", doc.from_account, {
        'withdraws_derived': total_withdrawals_derived2,
        'deposits_derived': total_deposits_derived2,
        'balance_derived': balance2  # Ensure proper indentation here as well
    })

    frappe.db.set_value("Float Purchase", doc.name, '_user_tags', balance)

def get_balance(account):

    conditions = {
        "account": account,
        "docstatus": 1,
        "type": "Deposit"
    }
    banking_account = frappe.get_doc("Banking Account", account)

    if banking_account is None:
        frappe.throw("Invalid account")

    opening_balance = banking_account.opening_balance

    deposits = _sum("Bank Transactions", "amount", filters=conditions)

    conditions["type"] = "Withdraw"

    withdraws = _sum("Bank Transactions", "amount", filters=conditions)

    balance = opening_balance + deposits

    balance -= withdraws

    return balance

def update_overdraft_value(doc, method=None):
    update_overdraft(doc.account_name)


def create_bank_transaction(type="Deposit", amount=0, account=None, **kwargs):
    if account is not None:
        transaction = frappe.get_doc({
            "doctype": "Bank Transactions",
            "type": type,
            "account": account,
            "amount": amount,
            "created_by": frappe.session.user,
            "reference": kwargs.get("reference", ""),
            "narration": kwargs.get("narration", ""),
            "posting_date": kwargs.get("posting_date", frappe.utils.now()),
            "transfer": kwargs.get("transfer", None)
        })

        transaction.save()
        transaction.submit()


def update_client_balance(doc, method=None):
    if doc.is_import == 0:
        _update_client_balances(doc)
    # enqueue(
    #     method=_update_client_balances(doc),
    #     queue="long",
    #     timeout=300,
    #     event=None,
    #     is_async=True,
    #     job_name=None,
    #     now=False,
    # )


def _update_client_balances(doc):
    from frappe.query_builder.functions import _sum
    posting_date = doc.posting_date
    total_deposits_derived = _sum("Float Sell", "amount", filters={
        # "docstatus": 1,
        "from_account": doc.account_name,
        # "posting_date": ["<=", getdate(posting_date)],
        "is_cancelled": 0
    }) or 0

    total_withdrawals_derived = _sum("Float Purchase", "amount", filters={
        # "docstatus": 1,
        "account_name": doc.account_name,
        # "posting_date": ["<=", getdate(posting_date)],
        "is_cancelled": 0
    }) or 0

    # update derived balance
    from mfis.savings.doctype.savings_account.savings_account import (calculate_account_balance,
                                                                      calculate_available_balance)
    balance = calculate_account_balance(doc.account)
    available_balance = calculate_available_balance(doc.account)

    frappe.db.set_value("Savings Account", doc.account, {
        'total_withdrawals_derived': total_withdrawals_derived,
        'total_deposits_derived': total_deposits_derived,
        'balance_derived': balance,
        'available_balance_derived': available_balance
    })

    # doc.reload()
    # doc.balance = balance
    frappe.db.set_value("Saving Transaction", doc.name, 'balance', balance)
    # doc.save()


def bulk_update_balances():
    accounts = frappe.db.get_list("Savings Account",
                                  filters={
                                      "status": "Active"
                                  },
                                  fields=["name", "balance_derived"],
                                  limit_page_length=7000
                                  )

    for index, account in enumerate(accounts, start=1):
        update_progress_bar("Updating account balances", index, len(accounts))
        balance = 0
        credits_derived = 0
        debits = 0

        transactions = frappe.db.get_list(
            "Saving Transaction",
            filters={
                "is_cancelled": 0,
                "account": account.name
            },
            fields=["amount", "credit", "debit", "name"],
            order_by='posting_date asc'
        )

        for transaction in transactions:
            credit = transaction["credit"]
            credits_derived += credit
            debit = transaction["debit"]
            debits += debit
            balance += credit - debit
            frappe.db.set_value("Saving Transaction", transaction["name"], {
                "balance": balance,
                "docstatus": 1
            })

        frappe.db.set_value("Savings Account", account.name, {
            "available_balance_derived": balance,
            "total_withdrawals_derived": debits,
            "balance_derived": balance,
            "total_deposits_derived": credits_derived,
            "updated_balance": '1'
        })


def update_last_transaction_date(doc, method=None):
    if doc.is_import == 0:
        # if saving_account:
        frappe.db.set_value("Savings Account", doc.account, {
            "last_transaction_date": doc.posting_date
        })


def create_transfer_transactions(doc, method=None):
    # if doc.type == "Transfer":
    # frappe.throw(f'{doc}')
    frappe.enqueue(
        method=create_bank_transaction,
        queue="short",
        timeout=300,
        account=doc.from_account,
        now=False,
        type="Withdraw",
        amount=doc.amount,
        reference=f'transfer-{doc.name}',
        narration=f"Transfer to {doc.to_account}",
        posting_date=doc.posting_date,
        transfer=doc.name
    )

    # create_bank_transaction(
    #     type="Withdraw",
    #     account=doc.from_account,
    #     amount=doc.amount,
    #     reference=f'transfer-{doc.name}',
    #     narration=f"Transfer to {doc.to_account}",
    #     posting_date=doc.posting_date)

    frappe.enqueue(
        method=create_bank_transaction,
        queue="short",
        timeout=300,
        now=False,
        account=doc.to_account,
        type="Deposit",
        amount=doc.amount,
        reference=f'transfer-{doc.name}',
        narration=f"Transfer to {doc.to_account}",
        posting_date=doc.posting_date,
        transfer=doc.name
    )
