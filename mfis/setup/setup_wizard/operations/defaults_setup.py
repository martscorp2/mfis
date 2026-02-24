import frappe
from frappe import _
from frappe.utils import cstr, getdate


# nosemgrep
def set_default_settings(args):
    # enable default currency
    frappe.db.set_value("Currency", args.get("currency"), "enabled", 1)

    global_defaults = frappe.get_doc("Global Defaults", "Global Defaults")
    global_defaults.update(
        {
            "current_fiscal_year": get_fy_details(args.get("fy_start_date"), args.get("fy_end_date")),
            "default_currency": args.get("currency"),
            "default_branch": args.get("branch_name"),
            "country": args.get("country"),
        }
    )

    global_defaults.save()

    system_settings = frappe.get_doc("System Settings")
    system_settings.email_footer_address = args.get("company_name")
    system_settings.save()


def get_fy_details(fy_start_date, fy_end_date):
    start_year = getdate(fy_start_date).year
    if start_year == getdate(fy_end_date).year:
        fy = cstr(start_year)
    else:
        fy = cstr(start_year) + "-" + cstr(start_year + 1)
    return fy