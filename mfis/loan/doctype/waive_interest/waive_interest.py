# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe
# import frappe
from frappe.model.document import Document
from mfis.loan.doctype.waive_loan import waive_loan as waive_loan_helper


class WaiveInterest(Document):

    def on_submit(self):
        waive_interest(self)


def waive_interest(doc, method=None):

    waive_loan_helper(doc, schedule_type=["interest"])
