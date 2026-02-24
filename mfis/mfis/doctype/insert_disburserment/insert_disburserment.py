# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import format_datetime

class InsertDisburserment(Document):
    def on_submit(self):
        """Automatically create a Loan Disbursement record when this document is submitted."""

        # Format the date as 'YYYY-MM-DD HH:mm:ss'
        current_datetime = format_datetime(self.date, "yyyy-MM-dd HH:mm:ss")

        # Use the logged-in user as Disbursed By (text field)
        disbursed_by_value = frappe.session.user

        # Create the Loan Disbursement record
        disbursement = frappe.get_doc({
            "doctype": "Loan Disbursement",
            "loan": self.loan,
            "branch": self.branch,
            "payment_type": self.payment_type,
            "disbursement_date": current_datetime,           # formatted datetime string
            "amount": self.amount,
            "disbursed_by": disbursed_by_value, # plain text
            "company": self.company
        })

        # Insert the record
        disbursement.insert(ignore_permissions=True)

        # Optional: submit the Loan Disbursement (if required by your workflow)
        # disbursement.submit()

        # Show confirmation message
        frappe.msgprint(
            f"✅ Loan Disbursement {disbursement.name} created successfully on {current_datetime}."
        )
