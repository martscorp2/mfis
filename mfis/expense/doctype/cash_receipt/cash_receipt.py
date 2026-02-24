import frappe
from frappe.model.document import Document
from datetime import datetime
from mfis.savings.doctype.saving_transaction.saving_transaction import create_deposit_transaction,validate_accounting_period


        
class CashReceipt(Document):
    
    def on_submit(self):
        #validate_accounting_period(self)
        for item in self.expenses:
            item_name = item.description
            total_amount = item.qty * item.cost
            debit = item.debit
            credit = item.credit
  
            # Create debit entry
            coa_account_debit = frappe.get_doc("Account", debit)
            data = coa_account_debit.root_type
            if data == "Asset":
                data = "Assets"
            elif data == "Expense":
                data = "Expenses"
            elif data == "Liability":
                data = "Liabilities"
            elif data == "Income":
                data = "Equity"
            debit_entry = frappe.get_doc({
                'doctype': 'General Ledger II',
                'account': debit,
                'label_for_report': coa_account_debit.name,  # Ensure this is a string
                'transaction_type': 1,
                'transaction_type_name': item_name,
                'posting_date': datetime.now().date(),
                'company': self.company,
                'branch': self.branch,
                'amount': total_amount,
                'parent_transaction': self.name,
                'credit': 0,
                'debit': total_amount,
                'main_parent': data,
                'sub_parent': coa_account_debit.account_type,
                'category': coa_account_debit.name  # Ensure this is a string
            })
            debit_entry.insert()
            debit_entry.submit()
            
            # Create credit entry
            coa_account_credit = frappe.get_doc("Account", credit)
            data = coa_account_credit.root_type
            if data == "Asset":
                data = "Assets"
            elif data == "Expense":
                data = "Expenses"
            elif data == "Liability":
                data = "Liabilities"
            elif data == "Income":
                data = "Equity"
            credit_entry = frappe.get_doc({
                'doctype': 'General Ledger II',
                'account': credit,
                'label_for_report': coa_account_credit.name,  # Ensure this is a string
                'transaction_type': 1,
                'transaction_type_name': item_name,
                'posting_date': datetime.now().date(),
                'company': self.company,
                'branch': self.branch,
                'parent_transaction': self.name,
                'amount': total_amount,
                'credit': total_amount,
                'debit': 0,
                'main_parent': data,
                'sub_parent': coa_account_credit.account_type,
                'category': coa_account_credit.name  # Ensure this is a string
            })
            credit_entry.insert()
            credit_entry.submit()
