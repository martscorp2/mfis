import frappe
from frappe.model.document import Document

class ConvertGuarantorToClient(Document):
    def after_insert(self):
        # This method will be triggered after a new record is inserted into Convert Guarantor To Client
        self.create_record_in_client()

    def create_record_in_client(self):
        # Create a new record in the "Client" DocType
        client_doc = frappe.get_doc({
            'doctype': 'Client',  # The name of the doctype for Client
        })

        # Get the metadata of the Convert Guarantor To Client DocType
        doc_meta = frappe.get_meta('Convert Guarantor To Client')

        # Loop through all fields in the Convert Guarantor To Client DocType
        for field in doc_meta.fields:
            fieldname = field.fieldname
            if hasattr(self, fieldname):  # Ensure the field exists in the current document
                value = getattr(self, fieldname)
                
                # Check if the field is a Table (Child Table)
                if field.fieldtype == 'Table' and value:
                    # Handle the child table field
                    for row in value:
                        client_doc.append(fieldname, row.as_dict())  # Append each row to the child table in Client
                else:
                    # Set the regular field value
                    client_doc.set(fieldname, value)

        # Insert the new document into the Client DocType
        client_doc.insert()
        frappe.db.commit()  # Commit the transaction to save the record
