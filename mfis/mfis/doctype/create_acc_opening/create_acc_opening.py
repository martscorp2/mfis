# Copyright (c) 2025, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import now
import uuid

class CreateAccOpening(Document):

    def on_submit(self):
        next_id = uuid.uuid4().hex
        branch = self.branch
        amount = self.debit
        date_to_use = self.posting_date
        deposit_type = "account opening3"

        frappe.db.sql("""
            INSERT INTO `tabSaving Transaction`
            (name, creation, modified, modified_by, owner, docstatus, account,
             transaction_type, transaction_type_name, posting_date, branch, amount,
             reference, description, is_parent, deposited_by, allow_charges,
             allow_overdraw, deposit, is_opening, account_branch)
            VALUES
            (%s, %s, %s, %s, %s, 1, %s,
             %s, %s, %s, %s, %s,
             %s, %s, 0, %s, %s,
             %s, %s, %s, %s)
        """, (
            str(next_id), date_to_use, date_to_use, frappe.session.user, frappe.session.user,
            self.account, "Deposit", deposit_type,
            self.posting_date, branch, amount,
            deposit_type, deposit_type,
            frappe.session.user, 0,
            0, amount, 1, branch
        ))

        # Commit transaction
        frappe.db.commit()
