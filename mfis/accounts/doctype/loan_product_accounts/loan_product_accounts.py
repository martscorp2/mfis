# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe
# import frappe
from frappe.model.document import Document

class LoanProductAccounts(Document):
	def validate(self):
		self.validate_duplicate_branch()

	def validate_duplicate_branch(self):
		if self.is_new():
			exists = frappe.db.exists("Loan Product Accounts", {
				"branch": self.branch,
				"loan_product": self.loan_product
			})

			if  exists:
				frappe.throw("Rule already exists")
