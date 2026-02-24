import frappe
from frappe import _
from frappe.desk.doctype.global_search_settings.global_search_settings import (
    update_global_search_doctypes,
)

from frappe.desk.page.setup_wizard.setup_wizard import make_records
from frappe.utils import cstr, getdate


def install(country=None):
    charge_type_types()
    posting_times()
    savings_transaction_types()
    loan_transaction_types()
    client_types()
    payment_methods()
    create_parties()
    loan_transaction_processing_strategy()
    update_global_search_doctypes()
    work_flows()
    workflow_action_masters()


def install_company(args):
    records = [
        {
            "doctype": "Company",
            "company_name": args.company_name,
            "abbr": args.company_abbr,
            "default_currency": args.currency,
            "country": args.country,
            "create_chart_of_accounts_based_on": "Standard Template",
            "chart_of_accounts": args.chart_of_accounts,
            "domain": args.domain,
            "is_group": 1
        },
        # Company
        {
            "doctype": "Branch",
            "branch_code": args.branch_code,
            "branch_name": args.main_branch_name,
            "company": args.company_name,
            "default_currency": args.currency,
            "country": args.country,
        },
    ]

    make_records(records)

    install_defaults(args)

    create_logo(args)


def get_fy_details(fy_start_date, fy_end_date):
    start_year = getdate(fy_start_date).year
    if start_year == getdate(fy_end_date).year:
        fy = cstr(start_year)
    else:
        fy = cstr(start_year) + "-" + cstr(start_year + 1)
    return fy


def install_defaults(args=None):
    curr_fiscal_year = get_fy_details(args.get("fy_start_date"), args.get("fy_end_date"))

    if args.get("fy_start_date"):
        doc = frappe.get_doc(
            {
                "doctype": "Fiscal Year",
                "year": curr_fiscal_year,
                "year_start_date": args.get("fy_start_date"),
                "year_end_date": args.get("fy_end_date"),
            }
        )

        doc.append("companies", {
            "company": args.get("args.company_name")
        })

        doc.insert(ignore_mandatory=True)

    bank_records = [
        {
            "account_name": args.bank_account,
            "type": 'Bank',
            "branch": args.branch_code,
            "chart_of_account": None,
            "doctype": "Banking Account",
            "active": 1,
            "company": args.company_name
        },
        {
            "account_name": "Cash",
            "type": 'Bank',
            "branch": args.branch_code,
            "chart_of_account": None,
            "doctype": "Banking Account",
            "active": 1,
            "company": args.company_name
        },
    ]
    make_records(bank_records)

    set_global_defaults(args, curr_fiscal_year)


def set_global_defaults(args, curr_fiscal_year):
    frappe.db.set_value("Currency", args.get("currency"), "enabled", 1)

    global_defaults = frappe.get_doc("Global Defaults", "Global Defaults")
    global_defaults.update(
        {
            "current_fiscal_year": curr_fiscal_year,
            "default_currency": args.get("currency"),
            # TODO change to company
            "default_branch": args.get("branch_code"),
            "default_company": args.get("args.company_name"),
            "country": args.get("country"),
        }
    )

    global_defaults.save()

    system_settings = frappe.get_doc("System Settings")
    system_settings.email_footer_address = args.get("company_name")
    system_settings.save()


def charge_type_types():
    records = [
        {
            "charge_type_name": "Specific Due date",
            "doctype": "Charge Time Type",
            "type": "Savings"
        },
        {
            "charge_type_name": "Savings Activation",
            "doctype": "Charge Time Type",
            "type": "Savings"
        },
        {
            "charge_type_name": "Monthly",
            "doctype": "Charge Time Type",
            "type": "Savings"
        },
        {
            "charge_type_name": "Annual",
            "doctype": "Charge Time Type",
            "type": "Savings"
        },
        {
            "charge_type_name": "Deposit",
            "doctype": "Charge Time Type",
            "type": "Savings"
        },
        {
            "charge_type_name": "Withdraw",
            "doctype": "Charge Time Type",
            "type": "Savings"
        },
        {
            "charge_type_name": "Loan Application",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Disbursement",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Principal due on installment",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Principal + Interest due on installment",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Interest due on installment",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Total Outstanding Loan Principal",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Repayment",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Percentage of Original Loan Principal per Installment",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Original Loan Principal",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Flat On Installment",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Loan Approval",
            "doctype": "Charge Time Type",
            "type": "Loan"
        },
        {
            "charge_type_name": "Account Creation",
            "doctype": "Charge Time Type",
            "type": "Savings"
        }
    ]

    make_records(records)


def posting_times():
    records = [
        {
            "doctype": "Posting Periods",
            "period_name": "Monthly"
        },
        {
            "doctype": "Posting Periods",
            "period_name": "Daily"
        },
        {
            "doctype": "Posting Periods",
            "period_name": "Weekly"
        },
        {
            "doctype": "Posting Periods",
            "period_name": "Quarterly"
        },
        {
            "doctype": "Posting Periods",
            "period_name": "Anually"
        }
    ]

    make_records(records)


def savings_transaction_types():
    records = [
        {
            "allow_create": 1,
            "credit": 1,
            "description": "Cash Collateral Deposit",
            "doctype": "Saving Transaction Type",
            "type_name": "Deposit",
            "alias_name": "deposit",
        },
        {
            "allow_create": 0,
            "credit": 1,
            "description": "Interest Posting",
            "doctype": "Saving Transaction Type",
            "type_name": "Apply Interest",
            "alias_name": "apply_interest",
        },
        {
            "allow_create": 1,
            "credit": 1,
            "description": "Pay Charges",
            "doctype": "Saving Transaction Type",
            "type_name": "Pay Charge",
            "alias_name": "pay_charge",
        },
        {
            "allow_create": 1,
            "credit": 0,
            "description": "Apply Charges",
            "doctype": "Saving Transaction Type",
            "type_name": "Apply Charge",
            "alias_name": "apply_charge",
        },
        {
            "allow_create": 1,
            "credit": 0,
            "description": "Cash withdraw",
            "doctype": "Saving Transaction Type",
            "type_name": "Withdraw",
            "alias_name": "withdraw",
        },
        {
            "allow_create": 1,
            "credit": 0,
            "description": "Transfer",
            "doctype": "Saving Transaction Type",
            "type_name": "Transfer",
            "alias_name": "transfer",
        }, {
            "allow_create": 0,
            "credit": 0,
            "description": "Loan Repayment",
            "doctype": "Saving Transaction Type",
            "type_name": "Loan Repayment",
            "alias_name": "loan_repayment",
        }, {
            "allow_create": 0,
            "credit": 0,
            "description": "Guarantee",
            "doctype": "Saving Transaction Type",
            "type_name": "Guarantee",
            "alias_name": "guarantee",
        }, {
            "allow_create": 0,
            "credit": 1,
            "description": "Guarantee Restored",
            "doctype": "Saving Transaction Type",
            "type_name": "Guarantee Restored",
            "alias_name": "guarantee_restored",
        }, {
            "allow_create": 0,
            "credit": 1,
            "description": "Dividend",
            "doctype": "Saving Transaction Type",
            "type_name": "Dividend",
            "alias_name": "dividend",
        }, {
            "allow_create": 0,
            "credit": 1,
            "description": "Waive Charges",
            "doctype": "Saving Transaction Type",
            "type_name": "Waive Charges",
            "alias_name": "waive_charges",
        },

    ]

    make_records(records)


def loan_transaction_types():
    records = [
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Disbursement"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Contra"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Waive Interest"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Repayment At Disbursement"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Write Off"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Marked for Rescheduling"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Recovery Repayment"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Waive Charges"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Apply Charges"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Apply Interest"
        },
        {
            "doctype": "Loan Transaction Type",
            "type_name": "Repayment"
        }
    ]

    make_records(records)


def client_types():
    records = [
        {
            "doctype": "Client Types",
            "type_name": "Individual"
        },
        {
            "doctype": "Client Types",
            "type_name": "Representatives"
        },
        {
            "doctype": "Client Types",
            "type_name": "Guarantors"
        },
        {
            "doctype": "Client Types",
            "type_name": "Staff"
        }
    ]

    make_records(records)


def payment_methods():
    records = [
        {
            "doctype": "Payment Method",
            "method_name": "Cash"
        },
        {
            "doctype": "Payment Method",
            "method_name": "Mobile Money"
        },
        {
            "doctype": "Payment Method",
            "method_name": "Savings Account"
        },
    ]

    make_records(records)


def loan_transaction_processing_strategy():
    records = [
        {
            "doctype": "Loan Transaction Processing Strategy",
            "strategy_name": "Penalties,Fees,Interest,Principal"
        },
        {
            "doctype": "Loan Transaction Processing Strategy",
            "strategy_name": "Principal,Interest,Penalties,Fees"
        },
        {
            "doctype": "Loan Transaction Processing Strategy",
            "strategy_name": "Interest,Principal,Penalties,Fees"
        }
    ]

    make_records(records)


def work_flows():
    records = [
        {
            "doctype": "Workflow State",
            "style": "Success",
            "workflow_state_name": "Activated"
        },
        {
            "doctype": "Workflow State",
            "style": "Danger",
            "workflow_state_name": "Deactivated"
        },
        {
            "doctype": "Workflow State",
            "style": "Success",
            "workflow_state_name": "Verified"
        },
        {
            "doctype": "Workflow State",
            "style": "Danger",
            "workflow_state_name": "Withdrawn"
        },
        {
            "doctype": "Workflow State",
            "style": "Danger",
            "workflow_state_name": "Closed"
        },
        {
            "doctype": "Workflow State",
            "style": "Danger",
            "workflow_state_name": "Written Off"
        },
        {
            "doctype": "Workflow State",
            "style": "Danger",
            "workflow_state_name": "Rescheduled"
        }
    ]

    make_records(records)


def workflow_action_masters():
    records = [
        {
            "doctype": "Workflow Action Master",
            "workflow_action_name": "Activate"
        },
        {
            "doctype": "Workflow Action Master",
            "workflow_action_name": "Deactivate"
        },
        {
            "doctype": "Workflow Action Master",
            "workflow_action_name": "Verify"
        },
        {
            "doctype": "Workflow Action Master",
            "workflow_action_name": "Withdraw"
        },
        {
            "doctype": "Workflow Action Master",
            "workflow_action_name": "Close"
        },
        {
            "doctype": "Workflow Action Master",
            "workflow_action_name": "Write off"
        },
        {
            "doctype": "Workflow Action Master",
            "workflow_action_name": "Reschedule"
        },
    ]

    make_records(records)


def create_logo(args):
    if args.get("attach_logo"):
        attach_logo = args.get("attach_logo").split(",")
        if len(attach_logo) == 3:
            filename, filetype, content = attach_logo
            _file = frappe.get_doc(
                {
                    "doctype": "File",
                    "file_name": filename,
                    "attached_to_doctype": "Website Settings",
                    "attached_to_name": "Website Settings",
                    "decode": True,
                }
            )
            _file.save()
            fileurl = _file.file_url
            frappe.db.set_value(
                "Website Settings",
                "Website Settings",
                "brand_html",
                "<img src='{0}' style='max-width: 40px; max-height: 25px;'> {1}".format(
                    fileurl, args.get("company_name")
                ),
            )

def create_parties():
    records = [
        # {"doctype": "Party Type", "party_type": "Client", "account_type": "Receivable"},
        # {"doctype": "Party Type", "party_type": "Supplier", "account_type": "Payable"},
        {"doctype": "Party Type", "party_type": "Employee", "account_type": "Payable"},
        {"doctype": "Party Type", "party_type": "Shareholder", "account_type": "Payable"},
        {"doctype": "Party Type", "party_type": "Savings Account", "account_type": "Payable"},
        {"doctype": "Party Type", "party_type": "Loan", "account_type": "Receivable"},
    ]

    make_records(records)
