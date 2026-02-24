# Copyright (c) 2024, Abbey and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document

class Guarantors_(Document):
    def validate(self):
        set_full_name(self)

def set_full_name(self):
    full_name = self.first_name
    if self.last_name:
        full_name = " ".join(filter(None, [self.first_name, self.last_name]))
    if self.middle_name:
        full_name = " ".join(filter(None, [self.first_name, self.middle_name, self.last_name]))

    self.full_name = full_name.upper()
