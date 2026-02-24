# Copyright (c) 2025, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class EditClientData(Document):

    def on_submit(self):
        if not self.client:
            return

        try:
            client_doc = frappe.get_doc("Client", self.client)

            # Update fields
            client_doc.mobile = self.contact
            client_doc.first_name = self.first_name
            client_doc.middle_name = self.middle_name
            client_doc.last_name = self.last_name
            client_doc.full_name = self.full_name

            client_doc.district2 = self.district
            client_doc.divisions2 = self.division
            client_doc.subcounty2 = self.sub_county
            client_doc.parish2 = self.parish
            client_doc.village2 = self.village
            client_doc.gender = self.gender
            client_doc.identifiers = self.identifiers

            # Save changes
            client_doc.save(ignore_permissions=True)
            frappe.db.commit()

        except Exception as e:
            frappe.throw(f"Failed to update Client: {str(e)}")
