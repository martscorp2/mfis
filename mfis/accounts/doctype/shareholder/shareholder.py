# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
from frappe.contacts.address_and_contact import load_address_and_contact, delete_contact_and_address
# import frappe
from frappe.model.document import Document


class Shareholder(Document):
    def onload(self):
        """Load address and contacts in `__onload`"""
        load_address_and_contact(self)

    def on_trash(self):
        delete_contact_and_address("Shareholder", self.name)

    def before_save(self):
        for entry in self.share_balance:
            entry.amount = entry.no_of_shares * entry.rate
