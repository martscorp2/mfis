# Copyright (c) 2025, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class MapSavingstoDeposit(Document):
    
    def on_submit(self):

        if self.deposit_id:
            frappe.db.set_value(
                "Deposit",               # Target Doctype
                self.deposit_id,         # Name of the linked Deposit record
                "savings_id",            # Field to update
                self.savings_transaction  # Value to set
            )
            frappe.db.commit()  # Ensure the change is saved
