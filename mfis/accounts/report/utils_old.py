import frappe
from frappe.utils import flt, formatdate, get_datetime_str

from mfis import get_company_currency, get_default_company
from mfis.accounts.doctype.fiscal_year.fiscal_year import get_from_and_to_date


def get_currency(filters):
    """
    Returns a dictionary containing currency information. The keys of the dict are
    - branch: The branch for which we are fetching currency information. if no
    branch is specified, it will fallback to the default branch.
    - branch currency: The functional currency of the said branch.
    - presentation currency: The presentation currency to use. Only currencies that
    have been used for transactions will be allowed.
    - report date: The report date.
    :param filters: Report filters
    :type filters: dict

    :return: str - Currency
    """
    branch = get_appropriate_branch(filters)
    branch_currency = get_company_currency(branch)
    presentation_currency = (
        filters["presentation_currency"] if filters.get("presentation_currency") else branch_currency
    )

    report_date = filters.get("to_date")

    if not report_date:
        fiscal_year_to_date = get_from_and_to_date(filters.get("to_fiscal_year"))["to_date"]
        report_date = formatdate(get_datetime_str(fiscal_year_to_date), "dd-MM-yyyy")

    currency_map = dict(
        branch=branch,
        branch_currency=branch_currency,
        presentation_currency=presentation_currency,
        report_date=report_date,
    )

    return currency_map


@frappe.whitelist()
def get_children(doctype, parent, company, is_root=False):
    from mfis.accounts.report.financial_statements import sort_accounts

    parent_fieldname = "parent_" + doctype.lower().replace(" ", "_")
    fields = ["name as value", "is_group as expandable"]
    filters = [["docstatus", "<", 2]]

    filters.append(['ifnull(`{0}`,"")'.format(parent_fieldname), "=", "" if is_root else parent])

    if is_root:
        fields += ["root_type", "report_type", "account_currency"] if doctype == "Account" else []
        filters.append(["company", "=", company])

    else:
        fields += ["root_type", "account_currency"] if doctype == "Account" else []
        fields += [parent_fieldname + " as parent"]

    acc = frappe.get_list(doctype, fields=fields, filters=filters)

    if doctype == "Account":
        sort_accounts(acc, is_root, key="value")

    return acc


def convert(value, from_, to, date):
    """
    convert `value` from `from_` to `to` on `date`
    :param value: Amount to be converted
    :param from_: Currency of `value`
    :param to: Currency to convert to
    :param date: exchange rate as at this date
    :return: Result of converting `value`
    """
    rate = get_rate_as_at(date, from_, to)
    converted_value = flt(value) / (rate or 1)
    return converted_value


def get_rate_as_at(date, from_currency, to_currency):
    """
    Gets exchange rate as at `date` for `from_currency` - `to_currency` exchange rate.
    This calls `get_exchange_rate` so that we can get the correct exchange rate as per
    the user's Accounts Settings.
    It is made efficient by memoising results to `__exchange_rates`
    :param date: exchange rate as at this date
    :param from_currency: Base currency
    :param to_currency: Quote currency
    :return: Retrieved exchange rate
    """

    # rate = __exchange_rates.get("{0}-{1}@{2}".format(from_currency, to_currency, date))
    # if not rate:
    # 	rate = get_exchange_rate(from_currency, to_currency, date) or 1
    # 	__exchange_rates["{0}-{1}@{2}".format(from_currency, to_currency, date)] = rate

    return 1


def convert_to_presentation_currency(gl_entries, currency_info, branch):
    """
    Take a list of GL Entries and change the 'debit' and 'credit' values to currencies
    in `currency_info`.
    :param gl_entries:
    :param currency_info:
    :return:
    """
    converted_gl_list = []
    presentation_currency = currency_info["presentation_currency"]
    branch_currency = currency_info["branch_currency"]

    account_currencies = list(set(entry["account_currency"] for entry in gl_entries))

    for entry in gl_entries:
        account = entry["account"]
        debit = flt(entry["debit"])
        credit = flt(entry["credit"])
        debit_in_account_currency = flt(entry["debit_in_account_currency"])
        credit_in_account_currency = flt(entry["credit_in_account_currency"])
        account_currency = entry["account_currency"]

        if len(account_currencies) == 1 and account_currency == presentation_currency:
            if debit_in_account_currency:
                entry["debit"] = debit_in_account_currency

            if credit_in_account_currency:
                entry["credit"] = credit_in_account_currency
        else:
            date = currency_info["report_date"]
            converted_debit_value = convert(debit, presentation_currency, branch_currency, date)
            converted_credit_value = convert(credit, presentation_currency, branch_currency, date)

            if entry.get("debit"):
                entry["debit"] = converted_debit_value

            if entry.get("credit"):
                entry["credit"] = converted_credit_value

        converted_gl_list.append(entry)

    return converted_gl_list


def get_appropriate_branch(filters):
    if filters.get("branch"):
        branch = filters["branch"]
    else:
        branch = get_default_company()

    return branch
