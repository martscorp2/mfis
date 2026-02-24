# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class LoanPortfolioTransfer(Document):
    def validate(self):
        if self.portfolio_from == self.portfolio_to:
            frappe.throw("Please select different officers")

    def on_submit(self):
        update_portfolio(self)


def update_portfolio(doc):

    loans = frappe.db.sql("""
        SELECT transfers.loan
        FROM `tabLoans Transfer` as transfers
        where transfers.parent = %(transfer)s
        """, {"transfer": doc.name}, as_dict=True)

    if loans is None:
        frappe.throw(f'Please select loans to transfer')

    if loans:
        for loan in loans:
            employee = frappe.get_doc("Employee", doc.portfolio_to)

            if employee:
                employee.append("loans", {
                    "loan": loan.loan
                })

            employee.save(ignore_permissions=True)

            frappe.db.set_value("Loan Application Plus", loan.loan, "credit_officer", doc.portfolio_to)

            frappe.db.delete("Loan Portifolio", {
                "parent": doc.portfolio_from,
                "parentfield": "loans",
                "parenttype": "Employee",
                "loan": loan.loan
            })


            # frappe.db.delete("Saving Portifolio", portfolio.portfolio_name)
