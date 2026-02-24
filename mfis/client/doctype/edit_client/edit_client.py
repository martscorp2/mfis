import frappe
from frappe.model.document import Document

class Edit_client(Document):

    def update_client_fields(self):
        """
        Updates the corresponding Client document with the fields from the Edit_client document,
        but only if the values are different. Also ensures the "Home Mobile" is unique.
        """
        client_name = self.client
        if not client_name:
            frappe.throw("Client is required to update Client fields.")

        # Check if "Home Mobile" is unique
        home_mobile = self.home_mobile
        if home_mobile:
            # Check for other Clients with the same Home Mobile
            existing_client = frappe.db.exists("Client", {"home_mobile": home_mobile})
            if existing_client and existing_client != client_name:  # Avoid checking against itself
                frappe.throw(f"Home Mobile {home_mobile} is already in use by another client.")

        client_doc = frappe.get_doc("Client", client_name)
        edit_client_fields = frappe.get_meta("Edit_client").fields

        for field in edit_client_fields:
            field_name = field.fieldname
            if field_name not in ["name", "owner", "modified", "modified_by", "creation", "docstatus", "idx", "client"]:  # Exclude standard fields and client link field
                if hasattr(self, field_name) and hasattr(client_doc, field_name):
                    new_value = self.get(field_name)
                    current_value = client_doc.get(field_name)

                    # Only update if the values are different
                    if new_value != current_value:
                        client_doc.set(field_name, new_value)

        # Handle child tables
        edit_client_child_tables = [f.fieldname for f in edit_client_fields if f.fieldtype == "Table"]

        for child_table_field in edit_client_child_tables:
            if hasattr(self, child_table_field) and hasattr(client_doc, child_table_field):
                client_doc.set(child_table_field, [])  # Clear existing child table in Client
                for row in self.get(child_table_field):
                    new_row = client_doc.append(child_table_field, {})
                    child_table_fields = frappe.get_meta(row.doctype).fields
                    for child_field in child_table_fields:
                        child_field_name = child_field.fieldname
                        if hasattr(row, child_field_name) and hasattr(new_row, child_field_name):
                            new_value = row.get(child_field_name)
                            current_value = new_row.get(child_field_name)

                            # Only update if the values are different
                            if new_value != current_value:
                                new_row.set(child_field_name, new_value)

        client_doc.save(ignore_permissions=True)  # Ensure updating even with permission restrictions.

    def on_submit(self):
        self.update_client_fields()
