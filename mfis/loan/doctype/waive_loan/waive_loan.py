# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document

from mfis.loan.doctype.waive_loan_helper import waive_loan as waive_service


class WaiveLoan(Document):
    def on_submit(self):
        waive_interest(self)



def waive_interest(doc, method=None):
    schedule_type = []

    if doc.waive_type == "Interest":
        schedule_type.append("interest")
    if doc.waive_type == "Fees":
        schedule_type.append("fees")
    if doc.waive_type == "Penalties":
        schedule_type.append("penalties")
    if doc.waive_type == "All":
        schedule_type = ["interest", "fees", "penalties"]

    waive_service(doc, schedule_type=schedule_type)
