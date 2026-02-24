import frappe
from frappe.model.document import Document
from datetime import datetime
from frappe.utils.background_jobs import enqueue


class ConsolidatedSalaryPayments(Document):
    def on_submit(self):
        company = self.company
        branch = self.branch
        amount = self.total_amount
        child_table = self.salary_data
        month_data = self.month

        staff_accountr = self.salary_accounts
        salary_expense_account = self.debit
        expense_cash_account = self.credit
        salary_payable_account = self.salary_payable

        posting_date = datetime.now().date()

        # 1. Debit Salary Expense Account, Credit Expense Cash Account
        self.create_gl_entry(
            account=salary_expense_account,
            debit=amount,
            credit=0,
            main_parent="Expenses",
            sub_parent="Expense Account",
            posting_date=posting_date,
            company=company,
            branch=branch
        )
        self.create_gl_entry(
            account=expense_cash_account,
            debit=0,
            credit=amount,
            main_parent="Assets",
            sub_parent="Expense Account",
            posting_date=posting_date,
            company=company,
            branch=branch
        )

        # 2. Debit Expense Cash Account, Credit Salary Payable Account
        self.create_gl_entry(
            account=expense_cash_account,
            debit=amount,
            credit=0,
            main_parent="Assets",
            sub_parent="Office Expenses",
            posting_date=posting_date,
            company=company,
            branch=branch
        )
        self.create_gl_entry(
            account=salary_payable_account,
            debit=0,
            credit=amount,
            main_parent="Liabilities",
            sub_parent="Payroll Liabilities",
            posting_date=posting_date,
            company=company,
            branch=branch
        )

        # Enqueue savings transactions for each staff
        for child in child_table:  # Use the exact child table fieldname

            loan = frappe.get_doc("Savings Account", child.account_number)
       
            amount_disbursed = child.net_pay_before_deductions
            account_number = child.account_number
            loan = None
            if child.loan:
                loan =  frappe.get_doc("Loan Application Plus", child.loan)

            loanam = child.loan_pay

            self.create_gl_entry(
                account=salary_payable_account,
                debit=amount_disbursed,
                credit=0,
                main_parent="Liabilities",
                sub_parent="Payroll Liabilities",
                posting_date=posting_date,
                company=company,
                branch=branch
            )
            self.create_gl_entry(
                account=staff_accountr,
                debit=0,
                credit=amount_disbursed,
                main_parent="Liabilities",
                sub_parent="Payroll Liabilities",
                posting_date=posting_date,
                company=company,
                branch=branch
            )
            # frappe.throw("2")
            transaction_type = frappe.get_value("Saving Transaction Type", {"type_name": "1"})
            saving_transaction = frappe.get_doc({
                'doctype': 'Saving Transaction',
                'account': account_number,
                'transaction_type': transaction_type,
                'posting_date': posting_date,
                'branch': self.branch,
                'amount': amount_disbursed,
                'client_account': account_number,
                'reference': self.name,
                'description': f'Deposit-{month_data}',
                'is_parent': 1,
                'allow_charges': 0
            })
            saving_transaction.insert()
            saving_transaction.submit()
            # frappe.throw("3")

            amount_disbursed_circle = 10000

            # 1. Transfer from Staff Account -> Staff Fund Account
            self.create_gl_entry(
                account=staff_accountr,            # Dr Staff Account
                debit=amount_disbursed_circle,
                credit=0,
                main_parent="Liabilities",
                sub_parent="Payroll Liabilities",
                posting_date=posting_date,
                company=company,
                branch=branch
            )
            self.create_gl_entry(
                account=staff_accountr,  # Cr Staff Fund (define on DocType)
                debit=0,
                credit=amount_disbursed_circle,
                main_parent="Liabilities",
                sub_parent="Reserved",
                posting_date=posting_date,
                company=company,
                branch=branch
            )
            # frappe.throw("4")
            saving_transaction = frappe.get_doc({
                'doctype': 'Saving Transaction',
                'account': account_number,
                'transaction_type': transaction_type,
                'posting_date': posting_date,
                'branch': self.branch,
                'amount': amount_disbursed_circle,
                'client_account': account_number,
                'reference': self.name,
                'description': f'Sacco Contribution',
                'is_parent': 1,
                'allow_charges': 0
            })

            saving_transaction.insert()
            saving_transaction.submit()

            branch_account = str(self.branch)
            braccount = ""
            if branch_account == "10":
                braccount = "10509626778791"
            elif branch_account == "20":
                braccount = "2050985639610"
            elif branch_account == "30":
                braccount = "305038516"

            # frappe.throw(f"{branch_account}---{braccount}")


            saving_transaction = frappe.get_doc({
                'doctype': 'Saving Transaction',
                'account': braccount,
                'transaction_type': transaction_type,
                'posting_date': posting_date,
                'branch': self.branch,
                'amount': amount_disbursed_circle,
                'client_account': braccount,
                'reference': self.name,
                'description': f'To Sacco Contribution',
                'is_parent': 1,
                'allow_charges': 0
            })
            saving_transaction.insert()
            saving_transaction.submit()
           
            if loan:
                # 2. Transfer from Staff Account -> Staff Fund or Loan Account
                # Decide target (loan vs staff fund) based on child row
                target_account =  frappe.db.get_value('Loan Product', loan.loan_type, 'loan_account')

                self.create_gl_entry(
                    account=staff_accountr,     # Dr Staff Account
                    debit=loanam,
                    credit=0,
                    main_parent="Liabilities",
                    sub_parent="Payroll Liabilities",
                    posting_date=posting_date,
                    company=company,
                    branch=branch
                )
                self.create_gl_entry(
                    account=target_account,    # Cr Staff Fund or Loan Account
                    debit=0,
                    credit=loanam,
                    main_parent="Liabilities",
                    sub_parent="Bank Loans" if target_account else "Staff Fund",
                    posting_date=posting_date,
                    company=company,
                    branch=branch
                )
                transaction_type = frappe.db.get_value("Loan Transaction Type", {"type_name": "Savings To Loan Transfer"})
              
                transaction = frappe.get_doc({
                    'doctype': 'Loan Transaction2',
                    'loan': loan.name,
                    'transaction_type': transaction_type,
                    'created_by': frappe.session.user,
                    'branch': loan.branch,
                    'amount': loanam,
                    'credit': loanam,
                    'reference': f'Savings to loan repayment  - (Salary)',
                    'description': f'Savings to loan  repayment - (Salary)',
                    'created_on': posting_date,
                    'status': 'Approved',
                    'payment_method': "Savings Account"
                })

           
                transaction.insert(ignore_permissions=True)
                transaction.flags.ignore_permissions = True
                transaction.submit()



                saving_transaction = frappe.get_doc({
                    'doctype': 'Saving Transaction',
                    'account': account_number,
                    'transaction_type': transaction_type,
                    'posting_date': posting_date,
                    'branch': loan.branch,
                    'amount': loanam,
                    'client_account': account_number,
                    'reference': self.name,
                    'description': f'Loan Repayment',
                    'is_parent': 1,
                    'allow_charges': 0
                })
                saving_transaction.insert()
                saving_transaction.submit()
       


    def create_gl_entry(self, account, debit, credit, main_parent, sub_parent, posting_date, company, branch):
        coa_account = frappe.get_doc("Account", account)
        gl_entry = frappe.get_doc({
            'doctype': 'General Ledger II',
            'account': account,
            'label_for_report': coa_account.name,
            'transaction_type': 2,
            'transaction_type_name': "Salary Payment",
            'posting_date': posting_date,
            'company': company,
            'branch': branch,
            'amount': debit if debit else credit,
            'credit': credit,
            'debit': debit,
            'main_parent': main_parent,
            'sub_parent': sub_parent,
            'category': coa_account.name
        })
        gl_entry.insert()
        gl_entry.submit()
