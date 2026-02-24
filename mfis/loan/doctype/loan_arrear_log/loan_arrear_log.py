# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
import frappe.utils
# import frappe
from frappe.model.document import Document
from frappe.utils import today, getdate


class LoanArrearLog(Document):
    pass


def calculate_arrears(current_date=None):
    if current_date is None:
        current_date = today()

    previous_date = frappe.utils.add_days(current_date, -1)

    query = """
    SELECT 
    COALESCE(SUM(schedules.principal_repaid_derived), 0) as principal_repaid, 
    COALESCE(SUM(schedules.interest_repaid_derived), 0) as interest_repaid, 
    COALESCE(SUM(schedules.penalties_repaid_derived), 0) as penalties_repaid,
    COALESCE(SUM(schedules.fees_repaid_derived), 0) as fees_repaid,
    COALESCE((SUM(schedules.principal) - SUM(schedules.principal_repaid_derived) - SUM(schedules.principal_written_off_derived)), 0) AS principal_arrear,
    COALESCE((SUM(schedules.interest_due) - SUM(schedules.interest_repaid_derived) - SUM(schedules.interest_written_off_derived) - SUM(schedules.interest_waived_derived)), 0) AS interest_arrear,
    COALESCE((SUM(schedules.penalties) - SUM(schedules.penalties_repaid_derived) - SUM(schedules.penalties_written_off_derived) - SUM(schedules.penalties_waived_derived)), 0) AS penalties_arrear,
    COALESCE((SUM(schedules.fees) - SUM(schedules.fees_repaid_derived) - SUM(schedules.fees_written_off_derived) - SUM(schedules.fees_waived_derived)), 0) AS fees_arrear
    FROM `tabLoan  Repayment Schedules` as schedules
    where total_due > 0
    and due_date = %(current_date)s
    """

    data = frappe.db.sql(query, {"current_date": current_date}, as_dict=True)

    total_paid = 0
    total_arrears = 0
    interest_arrear = 0
    if data:
        for row in data:
            total_paid += row["principal_repaid"]
            total_paid += row["interest_repaid"]
            total_paid += row["penalties_repaid"]
            total_paid += row["fees_repaid"]

            total_arrears += row["principal_arrear"]
            total_arrears += row["interest_arrear"]
            total_arrears += row["penalties_arrear"]
            total_arrears += row["fees_arrear"]

        data = data[0]

    doc = frappe.get_doc({
        "doctype": "Loan Arrear Log",
        "date": current_date,
        "interest_arrear": data["interest_arrear"],
        "principal_arrear": data["principal_arrear"],
        "penalty_arrear": data["penalties_arrear"],
        "total_due": total_arrears
    })

    doc.insert(ignore_permissions=True)



    return data
