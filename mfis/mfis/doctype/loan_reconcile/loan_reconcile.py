# Copyright (c) 2025, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class LoanReconcile(Document):

    def on_submit(self):
        # Get the Loan Transaction value from the current doc
        loan_transaction = self.loan_transaction

        if loan_transaction:
            # Fetch the Loan Repayment record
            repayment = frappe.db.sql(
                """
                SELECT name, flagged
                FROM `tabLoan Repayment`
                WHERE name = %s
                """,
                (loan_transaction,),
                as_dict=True
            )

            if repayment:
                # Check if already flagged
                if repayment[0].flagged != 1:
                    # Update flagged = 1
                    frappe.db.sql(
                        """
                        UPDATE `tabLoan Repayment`
                        SET flagged = 1
                        WHERE name = %s
                        """,
                        (repayment[0].name,)
                    )
                    frappe.db.commit()
                    frappe.msgprint(f"Loan Repayment {repayment[0].name} has been flagged.")
                else:
                    frappe.msgprint(f"Loan Repayment {repayment[0].name} is already flagged.")
            else:
                frappe.msgprint("No Loan Repayment record found for this Loan Transaction.")
