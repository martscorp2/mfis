import frappe
from frappe.desk.page.setup_wizard.setup_wizard import make_records


def execute():
    companies = frappe.get_list("Company")

    for company in companies:
        branches = frappe.get_list("Branch")

        for branch in branches:
            bank_records = [
                {
                    "account_name": "Bank Default",
                    "type": 'Bank',
                    "branch": branch.name,
                    "chart_of_account": None,
                    "doctype": "Banking Account",
                    "active": 1,
                    "company": company.name
                },
                {
                    "account_name": "Cash",
                    "type": 'Bank',
                    "branch": branch.name,
                    "chart_of_account": None,
                    "doctype": "Banking Account",
                    "active": 1,
                    "company": company.name
                },
            ]

            make_records(bank_records)