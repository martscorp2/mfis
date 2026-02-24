# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe
# import frappe
from frappe.model.document import Document

class AccountingRule(Document):

	def validate(self):
		self.validate_credit_debit_exist()

	def validate_credit_debit_exist(self):
		entry_types = [account.entry_type for account in self.accounts if account.entry_type]

		if "credit" not in entry_types:
			frappe.throw("Please add credit account(s)")

		if "debit" not in entry_types:
			frappe.throw("Please add debit account(s)")

	def on_change(self):
		self.create_rule_name()
	def create_rule_name(self):
			self.rule_name = f"{self.branch_abbr}-{self.saving_product or self.loan_product_name}-{self.transaction_type_name}"

			if self.saving_charge_name is not None:
				self.rule_name = f"{self.branch_abbr}-{self.saving_product or self.loan_product_name}-{self.transaction_type_name}-{self.saving_charge_name}"
			if self.loan_charge_name is not None:
				self.rule_name = f"{self.branch_abbr}-{self.saving_product or self.loan_product_name}-{self.transaction_type_name}-{self.loan_charge_name}"