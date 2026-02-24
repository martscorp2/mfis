# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document

import frappe

class Employee(Document):

	def on_change(self):
		attach_to_branch(self)
		attach_to_account(self)
		attach_roles_and_modules(self)

def attach_to_branch(doc):
	user_perms = {
		"doctype": "User Permission",
		"user": doc.user,
		"allow": "Branch",
		"for_value": doc.branch,
		"is_default": doc.is_default,
		"apply_to_all_doctypes": 1
	}
	user_perm_exist = frappe.db.exists(user_perms)
	if not user_perm_exist:
		user_permission = frappe.get_doc(user_perms)
		user_permission.save()




def attach_roles_and_modules(doc):
	users = frappe.get_doc("User", doc.user)
	if users:
		frappe.db.set_value("User", doc.user, {
			"role_profile_name": doc.roles,
			"module_profile": doc.modules
		})


def attach_to_account(doc, method=None):
	clients = frappe.db.sql(
		"""
		SELECT portfolio.account as account
		FROM `tabSaving Portifolio` as portfolio
		WHERE
			portfolio.parenttype = 'Employee'
			and 
			portfolio.parent = %(doc_name)s
			and
			portfolio.parentfield = 'clients'
		""",
		{
			"doc_name": doc.name
		},
		as_dict=True
	)

	if len(clients) > 0:
		for client in clients:

			account = frappe.get_doc("Savings Account", client.account)

			if account:
				frappe.db.set_value("Savings Account", client.account, "staff_id", doc.name)

			delete_duplicate_portfolios(doc, client.account)


def attach_to_loan(doc, method=None):
	loans = frappe.db.sql(
		"""
        SELECT portfolio.loan as loan
        FROM `tabLoan Portifolio` as portfolio
        WHERE
            portfolio.parenttype = 'Employee'
            and 
            portfolio.parent = %(doc_name)s
            and
            portfolio.parentfield = 'loans'
        """,
		{
			"doc_name": doc.name
		},
		as_dict=True
	)

	if len(loans) > 0:
		for client in loans:

			loan = frappe.get_doc("Loan", client.loan)

			if loan:
				frappe.db.set_value("Loan", client.loan, "credit_officer", doc.name)

			delete_duplicate_portfolios_loan(doc, client.loan)


def delete_duplicate_portfolios(doc, account):
	clients = frappe.db.sql(
		"""
        SELECT portfolio.account as account,
        portfolio.name as portfolio_name
        FROM `tabSaving Portifolio` as portfolio
        WHERE
            portfolio.parenttype = 'Employee'
            and 
            portfolio.account = %(accounts)s
            and
            portfolio.parentfield = 'clients'
            and 
            portfolio.parent != %(employee)s
        """,
		{
			"accounts": account,
			"employee": doc.name
		},
		as_dict=True
	)

	if len(clients) > 0:
		for client in clients:
			frappe.db.delete("Saving Portifolio", client.portfolio_name)


def delete_duplicate_portfolios_loan(doc, loan):
	clients = frappe.db.sql(
		"""
        SELECT portfolio.loan as loan,
        portfolio.name as portfolio_name
        FROM `tabLoan Portifolio` as portfolio
        WHERE
            portfolio.parenttype = 'Employee'
            and 
            portfolio.loan = %(accounts)s
            and
            portfolio.parentfield = 'clients'
            and 
            portfolio.parent != %(employee)s
        """,
		{
			"loans": loan,
			"employee": doc.name
		},
		as_dict=True
	)

	if len(clients) > 0:
		for client in clients:
			frappe.db.delete("Loan Portifolio", client.portfolio_name)




