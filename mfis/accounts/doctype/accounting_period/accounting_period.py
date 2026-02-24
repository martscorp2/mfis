# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from mfis.accounts.general_ledger import ClosedAccountingPeriod


class OverlapError(frappe.ValidationError):
    pass


class AccountingPeriod(Document):
    def validate(self):
        self.validate_overlap()
        self.set_period_title()

    def before_insert(self):
        self.bootstrap_doctypes_for_closing()

    # def autoname(self):
    #     branch_abbr = frappe.get_cached_value("Branch", self.branch, "abbr")
    #     self.name = " - ".join([self.period_name, branch_abbr])

    def set_period_title(self):
        branch_abbr = frappe.get_cached_value("Branch", self.branch, "abbr")
        self.title = "-".join([branch_abbr, self.start_date, self.end_date])

    def validate_overlap(self):
        existing_accounting_period = frappe.db.sql(
            """select name from `tabAccounting Period`
            where (
                (%(start_date)s between start_date and end_date)
                or (%(end_date)s between start_date and end_date)
                or (start_date between %(start_date)s and %(end_date)s)
                or (end_date between %(start_date)s and %(end_date)s)
            ) and name!=%(name)s and branch=%(branch)s""",
            {
                "start_date": self.start_date,
                "end_date": self.end_date,
                "name": self.name,
                "branch": self.branch,
            },
            as_dict=True,
        )



        if len(existing_accounting_period) > 0:
            frappe.throw(
                _("Accounting Period overlaps with {0}").format(existing_accounting_period[0].get("name")),
                OverlapError,
            )

    @frappe.whitelist()
    def get_doctypes_for_closing(self):
        docs_for_closing = []
        # get period closing doctypes from all the apps
        doctypes = frappe.get_hooks("period_closing_doctypes")

        closed_doctypes = [{"document_type": doctype, "closed": 0} for doctype in doctypes]
        for closed_doctype in closed_doctypes:
            docs_for_closing.append(closed_doctype)

        return docs_for_closing

    def bootstrap_doctypes_for_closing(self):
        if len(self.closed_documents) == 0:
            for doctype_for_closing in self.get_doctypes_for_closing():
                self.append(
                    "closed_documents",
                    {"document_type": doctype_for_closing.document_type, "closed": doctype_for_closing.closed},
                )


def close_day():
    today = frappe.utils.today()
    period_to_close = frappe.db.sql("""
                    SELECT closed, docs.name as doc_name, period.name as id, docs.document_type
                    FROM `tabClosed Document` as docs
                    LEFT JOIN `tabAccounting Period` as period on docs.parent = period.name
                    where
                    period.end_date = %(today)s
                    """, {"today": today}, as_dict=True)

    if len(period_to_close) > 0:
        for doc in period_to_close:
            frappe.db.set_value("Closed Document", doc["doc_name"], "closed", 1)


@frappe.whitelist(allow_guest=True)
def mark_day_closed(doc):
    try:
        # Update the 'disabled' field of the submitted document
        frappe.db.set_value("Accounting Period", doc, "disabled", 1)
        
        # Retrieve the list of 'Closed Document' entries related to the given doc
        period_to_close = frappe.db.get_list("Closed Document", filters={"parent": doc}, pluck="name")
        
        # Log the doc for debugging purposes
        frappe.logger().info(f"Document to close: {doc}")
        
        # Check if there are any periods to close
        if len(period_to_close) > 0:
            for period in period_to_close:
                # Set the 'closed' field to 1 for each 'Closed Document' entry
                frappe.db.set_value("Closed Document", period, "closed", 1)

        return f"Document {doc} and related periods have been marked closed."

    except Exception as e:
        # Handle any exceptions and provide a meaningful error message
        frappe.throw(f"An error occurred while marking the document closed: {str(e)}")

import frappe
from frappe.utils import getdate

@frappe.whitelist(allow_guest=True)
def get_general_ledger_summary(start_date, end_date):
    try:
        # Convert input to proper date format
        start_date = getdate(start_date)
        end_date = getdate(end_date)

        # Debugging: Log received input
        frappe.logger().info(f"Fetching General Ledger data from {start_date} to {end_date}")

        # Execute query
        data = frappe.db.sql("""
            SELECT account, SUM(debit) AS total_debit, SUM(credit) AS total_credit
            FROM `tabGeneral Ledger II`
            WHERE posting_date BETWEEN %s AND %s
            GROUP BY account
        """, (start_date, end_date), as_dict=True)

        # Debugging: Log SQL result
        frappe.logger().info(f"Query Result: {data}")

        return data or []
    except Exception as e:
        frappe.log_error(f"Error fetching general ledger summary: {str(e)}")
        frappe.throw("An error occurred while fetching ledger summary.")


@frappe.whitelist()
def mark_month_closed(doc):
    try:
        # Update the 'disabled' field of the submitted document
        frappe.db.set_value("Fiscal Month", doc, "disabled", 1)
        
        # Retrieve the list of 'Closed Document' entries related to the given doc
        closed_documents_to_close = frappe.db.get_list("Closed Document", filters={"parent": doc}, pluck="name")
        
        # Log the doc for debugging purposes
        frappe.logger().info(f"Document to close: {doc}")
        
        # Check if there are any Closed Documents to close
        if len(closed_documents_to_close) > 0:
            for period in closed_documents_to_close:
                # Set the 'closed' field to 1 for each 'Closed Document' entry
                frappe.db.set_value("Closed Document", period, "closed", 1)
        
        # Retrieve the list of 'Accounting Period' entries where month matches the given doc
        accounting_periods_to_close = frappe.db.get_list("Accounting Period", filters={"month": doc}, pluck="name")

        # Log the accounting periods for debugging purposes
        frappe.logger().info(f"Accounting periods to close for month {doc}: {accounting_periods_to_close}")
        
        # Check if there are any Accounting Periods to close
        if len(accounting_periods_to_close) > 0:
            for period in accounting_periods_to_close:
                # Set the 'disabled' and 'closed' fields to 1 for each 'Accounting Period' entry
                frappe.db.set_value("Accounting Period", period, "disabled", 1)
                frappe.db.set_value("Accounting Period", period, "disabled", 1)

        return f"Document {doc} and related periods have been marked closed and relevant accounting periods disabled and closed."

    except Exception as e:
        # Handle any exceptions and provide a meaningful error message
        frappe.throw(f"An error occurred while marking the document closed: {str(e)}")

@frappe.whitelist()
def mark_fiscal_year_closed(doc):
    try:
        # Disable the Fiscal Year entry
        frappe.db.set_value("Fiscal Year", doc, "disabled", 1)
        
        # Log the fiscal year for debugging purposes
        frappe.logger().info(f"Fiscal year to close: {doc}")
        
        # Retrieve the list of Fiscal Month entries related to the given fiscal year
        fiscal_months_to_close = frappe.db.get_list("Fiscal Month", filters={"financialyear": doc}, pluck="name")
        
        # Check if there are any fiscal months to close
        if len(fiscal_months_to_close) > 0:
            for month in fiscal_months_to_close:
                # Disable each Fiscal Month entry
                frappe.db.set_value("Fiscal Month", month, "disabled", 1)
                
                # Retrieve and close related Closed Document entries
                closed_documents_to_close = frappe.db.get_list("Closed Document", filters={"parent": month}, pluck="name")
                if len(closed_documents_to_close) > 0:
                    for period in closed_documents_to_close:
                        frappe.db.set_value("Closed Document", period, "closed", 1)
                
                # Retrieve and close related Accounting Period entries
                accounting_periods_to_close = frappe.db.get_list("Accounting Period", filters={"financialyear": doc}, pluck="name")
                if len(accounting_periods_to_close) > 0:
                    for period in accounting_periods_to_close:
                        frappe.db.set_value("Accounting Period", period, "disabled", 1)
                        frappe.db.set_value("Accounting Period", period, "disabled", 1)

        return f"Fiscal year {doc} and all related periods have been marked closed."

    except Exception as e:
        # Handle any exceptions and provide a meaningful error message
        frappe.throw(f"An error occurred while marking the fiscal year closed: {str(e)}")
