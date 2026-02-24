# Copyright (c) 2025, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import getdate, nowdate, add_days
from frappe.utils import getdate, nowdate
from datetime import timedelta

class FlagDepositRecords(Document):
    def on_submit(self):
        today = getdate(nowdate())
        yesterday = add_days(today, -1)
       
        account = self.account
        transaction_type = self.transaction_type  # Deposit, Withdraw, Loan Repayment, Saving Transaction, etc.

        if not account:
            frappe.throw("⚠️ Please enter an Account before submitting.")
        if not transaction_type:
            frappe.throw("⚠️ Please select a Transaction Type before submitting.")

        # Map transaction types to their actual DocTypes
        doctype_map = {
            "Deposit": "Deposit",
            "Withdraw": "Withdraw",
            "Loan Repayment": "Loan Repayment",
            "Saving Transaction": "Saving Transaction"
        }

        if transaction_type not in doctype_map:
            frappe.throw(f"❌ Unknown Transaction Type: {transaction_type}")

        doctype = doctype_map[transaction_type]

        # --- Fetch all records linked to this account ---
        records = frappe.db.get_all(
            doctype,
            filters={"name": account},
            fields=["name", "flagged", "creation"]
        )

        if not records:
            frappe.throw(f"❌ No {doctype} transactions found for account {account}.")

        flagged_count = 0

        for rec in records:
            creation_date = getdate(rec.creation)
            if  self.temp_pwd != "18640":
                today = getdate(nowdate())
                creation_date = getdate(rec.creation)

                # normal allowed limit = yesterday
                allowed_from = today - timedelta(days=1)

                # if today is Monday, allow Saturday too
                if today.strftime("%A") == "Monday":
                    allowed_from = today - timedelta(days=2)

                if creation_date < allowed_from:
                    frappe.throw(
                        f"❌  {rec.name} was created two days ago or earlier. "
                        "Only deposits created today or yesterday can be flagged."
                    )
                    frappe.throw("❌ Only records created today or yesterday can be flagged, or enter correct temp password.")
                # Only flag if not already flagged
            if not rec.flagged:
                frappe.db.set_value(doctype, rec.name, "flagged", 1)

                # ✅ Corrected: Flag all Saving Transactions where deposit = rec.name
                if doctype == "Deposit":
                    frappe.db.set_value(
                        "Saving Transaction",
                        {"deposit": rec.name},
                        "flagged", 1
                    )
                    frappe.db.commit()

                flagged_count += 1

        if flagged_count == 0:
            frappe.msgprint(f"⚠️ All {doctype} transactions for account {account} were already flagged.")
        else:
            frappe.msgprint(f"✅ Flagged {flagged_count} {doctype} transaction(s) associated with {account}.")

        frappe.db.commit()