import frappe
from frappe.model.document import Document
from frappe.utils import nowdate
from frappe import _

class WriteOffLoanII(Document):
    def get_vault2(self, br):
        # Fetch branch document
        branch = frappe.get_doc("Branch", br)
        
        # Optionally fetch account info (unused here)
        # accounter = frappe.get_doc("Account", branch.loan_fund_account)
        
        # Provision category (system vault)
        system_vault = branch.provision_for_bad_loans

        # Run SQL query with correct table name quoting
        data = frappe.db.sql("""
            SELECT 
                COALESCE(SUM(debit), 0) AS total_debit, 
                COALESCE(SUM(credit), 0) AS total_credit
            FROM `tabGeneral Ledger II`
            WHERE category = %(system_vault)s
        """, {"system_vault": system_vault}, as_dict=True)

        if not data:
            return 0

        total_debit = data[0]["total_debit"]
        total_credit = data[0]["total_credit"]

        return  total_credit - total_debit 


    def on_submit(self):
        waive_type = self.waive_type
        loan = frappe.get_doc("Loan Application Plus", self.loan)
        vault_amount  = float(self.get_vault2(loan.branch))
        loan_product = frappe.get_doc("Loan Product", loan.loan_type)

        if vault_amount > float(self.amount):

            if waive_type == "Interest":
                provision_for_bad_debts_account = frappe.get_doc("Account", loan_product.provision_for_bad_debts_account)
                interest_receivables_account = frappe.get_doc("Account", loan_product.interest_receivables_account)

                # Handle provision for bad debts account
                main_parent = provision_for_bad_debts_account.root_type
                main_parent = self.get_main_parent(main_parent)

                transaction = frappe.get_doc({
                    'doctype': 'General Ledger II',
                    'account': provision_for_bad_debts_account,
                    'transaction_type': 1,
                    'transaction_type_name': "Interest Write Off",
                    'posting_date': nowdate(),
                    'company': loan.company,
                    'branch': loan.branch,
                    'amount': self.amount,
                    'debit': self.amount,
                    'credit': 0,
                    'main_parent': "Liabilities",
                    'sub_parent': provision_for_bad_debts_account.account_type,
                    'category': provision_for_bad_debts_account.name,
                    'loan': self.loan
                })
                transaction.insert()
                transaction.submit()

                # Handle interest receivables account
                main_parent = interest_receivables_account.root_type
                main_parent = self.get_main_parent(main_parent)

                transaction = frappe.get_doc({
                    'doctype': 'General Ledger II',
                    'account': interest_receivables_account,
                    'transaction_type': 1,
                    'transaction_type_name': "Interest Write Off",
                    'posting_date': nowdate(),
                    'company': loan.company,
                    'branch': loan.branch,
                    'amount': self.amount,
                    'debit': 0,
                    'credit': self.amount,
                    'main_parent': main_parent,
                    'sub_parent': interest_receivables_account.account_type,
                    'category': interest_receivables_account.name,
                    'loan': self.loan
                })
                transaction.insert()
                transaction.submit()

            elif waive_type == "Principle":
                provision_for_bad_debts_account = frappe.get_doc("Account", loan_product.provision_for_bad_debts_account)
                principal_outstanding_account = frappe.get_doc("Account", loan_product.principle_outstanding_account)

                # Handle provision for bad debts account
                main_parent = provision_for_bad_debts_account.root_type
                main_parent = self.get_main_parent(main_parent)

                transaction = frappe.get_doc({
                    'doctype': 'General Ledger II',
                    'account': provision_for_bad_debts_account,
                    'transaction_type': 1,
                    'transaction_type_name': "Principal Write Off",
                    'posting_date': nowdate(),
                    'company': loan.company,
                    'branch': loan.branch,
                    'amount': self.amount,
                    'debit': self.amount,
                    'credit': 0,
                    'main_parent': "Liabilities",
                    'sub_parent': provision_for_bad_debts_account.account_type,
                    'category': provision_for_bad_debts_account.name,
                    'loan': self.loan
                })
                transaction.insert()
                transaction.submit()

                # Handle principal outstanding account
                main_parent = principal_outstanding_account.root_type
                main_parent = self.get_main_parent(main_parent)

                transaction = frappe.get_doc({
                    'doctype': 'General Ledger II',
                    'account': principal_outstanding_account,
                    'transaction_type': 1,
                    'transaction_type_name': "Principal Write Off",
                    'posting_date': nowdate(),
                    'company': loan.company,
                    'branch': loan.branch,
                    'amount': self.amount,
                    'debit': 0,
                    'credit': self.amount,
                    'main_parent': main_parent,
                    'sub_parent': principal_outstanding_account.account_type,
                    'category': principal_outstanding_account,
                    'loan': self.loan
                })
                transaction.insert()
                transaction.submit()
        else:
            frappe.throw(f"Failed to Write Off-{waive_type} Due to <span style='color:red;'> Insufficient Balance on</span> <span style='color:red;'>Provision For Bad Loans</span> <br> Amount to Write Off : <span style='color:green;'>{(self.amount):,}</span> <br> Provision For Bad Loans : <span style='color:red;'>{vault_amount:,}</span>")

    def get_main_parent(self, root_type):
        # Helper function to determine the main parent category
        return {
            "Asset": "Assets",
            "Expense": "Expenses",
            "Liability": "Liabilities",
            "Income": "Income",
            "Equity": "Equity"
        }.get(root_type, root_type)
