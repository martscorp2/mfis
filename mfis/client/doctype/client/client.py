# Copyright (c) 2022, Abbey and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document
import frappe
from frappe.utils import now, get_date_str, today, cint, getdate


class Client(Document):
    def set_full_name(self):
        full_name = self.first_name
        if self.last_name:
            full_name = " ".join(filter(None, [self.first_name, self.last_name]))
        if self.middle_name:
            full_name = " ".join(filter(None, [self.first_name, self.middle_name, self.last_name]))

        self.full_name = full_name.upper()


    def validate(self):
        # verify_officer(self)
        self.set_full_name()

    def validate_update_after_submit(self):
        self.set_full_name()

    def autoname(self):
        if self.external_id is not None:
            self.name = self.external_id

    def validate_address(self):
        address_types = [a.address_type for a in self.addresses if a.address_type]

        if "Residential" not in address_types:
            frappe.throw(f"Please enter Residential address")

        if "Work" not in address_types:
            frappe.throw(f"Please enter Work address")

    def validate_phone_numbers(self):
        if self.mobile == self.home_mobile:
            frappe.throw("Both home and mobile phone numbers cant be the same")

    def on_change(self):
        verify_officer(self)

    def on_submit(self):
        verify_officer(self)

@frappe.whitelist()
def change_officer(**kwargs):
    # Fetching Document
    savings_account = kwargs.get('account')
    doc = frappe.get_doc("Client", savings_account)
    staff_id = kwargs.get('staff_id')
    
    # Updating Document
    doc.staff_id = staff_id
    
    # Saving Document
    doc.save()
    # Database Update
    frappe.db.set_value("Client", savings_account, {
        'staff_id': staff_id
    })

@frappe.whitelist()
def change_officer3(**kwargs):
    # Fetching Document
    savings_account = kwargs.get('account')
    doc = frappe.get_doc("Loan Application Plus", savings_account)
    staff_id = kwargs.get('staff_id')
    
    # Updating Document
    doc.loan_portfolio = staff_id
    
    # Saving Document
    doc.save()
    # Database Update
    frappe.db.set_value("Loan Application Plus", savings_account, {
        'loan_portfolio': staff_id
    })
def verify_officer(doc, method=None):
    old_doc = doc.get_doc_before_save()
    if not doc.staff_id and doc.workflow_state2 in ["Approved", "Activated"]:
        frappe.throw("Please attach officer")
