# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from mfis.banking.doctype.banking_account.banking_account import get_balance
from mfis.savings.doctype.saving_transaction_type.saving_transaction_type import get_saving_transaction_type


class FloatRequest(Document):
	pass


def check_for_float(doc, method=None):
	overdraw = 0

	banking_settings = frappe.get_single("Banking Settings")

	use_float = banking_settings.use_float

	if str(use_float) == '1':
		user_roles = frappe.get_roles(frappe.session.user)

		if banking_settings.exception_role not in user_roles:

			float_account = frappe.db.get_value("Employee", {
				"user": frappe.session.user
			}, "account")

			if float_account:
				overdraw = frappe.db.get_value("Banking Account", float_account, "overdraw")

			if float_account is None:
				frappe.throw("No float account attached, please contact admin")


			if doc.type == "Withdraw":
				balance = get_balance(float_account)

				if balance < doc.amount:
					if str(banking_settings.allow_overdraw) == '0':
						frappe.throw(f"Insufficient balance, {balance, ','}")

					else:
						if float(overdraw) > float(banking_settings.maximum_overdraw):
							frappe.throw(f"You have exceeded your overdraw, Insufficient balance")



