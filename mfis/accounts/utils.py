import functools
import re
from json import loads
from typing import TYPE_CHECKING, List, Optional, Tuple

import frappe
import frappe.defaults
from frappe import _, qb, throw
from frappe.model.meta import get_field_precision
from frappe.query_builder import AliasedQuery, Criterion, Table
from frappe.query_builder.functions import Sum
from frappe.query_builder.utils import DocType

from frappe.utils import (
    cint,
    create_batch,
    cstr,
    flt,
    formatdate,
    get_number_format_info,
    getdate,
    now,
    nowdate,
)

from pypika import Order
from pypika.terms import ExistsCriterion


class FiscalYearError(frappe.ValidationError):
    pass


# for naming cost centers and chart of accounts
def get_autoname_with_number(number_value, doc_title, company=None, branch=None):
    """append title with prefix as number and suffix as branch's abbreviation separated by '-'"""
    company_abbr = frappe.get_cached_value("Company", company, "abbr")
    parts = [doc_title.strip(), company_abbr]

    if branch is not None:
        branch_abbr = frappe.get_cached_value("Branch", branch, "abbr")
        parts = [doc_title.strip(), branch_abbr]

    if cstr(number_value).strip():
        parts.insert(0, cstr(number_value).strip())

    return " - ".join(parts)

@frappe.whitelist()
def get_balance_on(
        account=None,
        date=None,
        party_type=None,
        party=None,
        company=None,
        in_account_currency=True,
        cost_center=None,
        ignore_account_permission=False,
):
    if not account and frappe.form_dict.get("account"):
        account = frappe.form_dict.get("account")
    if not date and frappe.form_dict.get("date"):
        date = frappe.form_dict.get("date")
    if not party_type and frappe.form_dict.get("party_type"):
        party_type = frappe.form_dict.get("party_type")
    if not party and frappe.form_dict.get("party"):
        party = frappe.form_dict.get("party")
    if not cost_center and frappe.form_dict.get("cost_center"):
        cost_center = frappe.form_dict.get("cost_center")

    cond = ["is_cancelled=0"]
    if date:
        cond.append("posting_date <= %s" % frappe.db.escape(cstr(date)))
    else:
        # get balance of all entries that exist
        date = nowdate()

    if account:
        acc = frappe.get_doc("Account", account)

    try:
        year_start_date = get_fiscal_year(date, company=company, verbose=0)[1]
    except FiscalYearError:
        if getdate(date) > getdate(nowdate()):
            # if fiscal year not found and the date is greater than today
            # get fiscal year for today's date and its corresponding year start date
            year_start_date = get_fiscal_year(nowdate(), verbose=1)[1]
        else:
            # this indicates that it is a date older than any existing fiscal year.
            # hence, assuming balance as 0.0
            return 0.0

    if account:
        report_type = acc.report_type
    else:
        report_type = ""

    if cost_center and report_type == "Profit and Loss":
        cc = frappe.get_doc("Cost Center", cost_center)
        if cc.is_group:
            cond.append(
                """ exists (
                select 1 from `tabCost Center` cc where cc.name = gle.cost_center
                and cc.lft >= %s and cc.rgt <= %s
            )"""
                % (cc.lft, cc.rgt)
            )

        else:
            cond.append("""gle.cost_center = %s """ % (frappe.db.escape(cost_center, percent=False),))

    if account:

        if not (frappe.flags.ignore_account_permission or ignore_account_permission):
            acc.check_permission("read")

        # different filter for group and ledger - improved performance
        if acc.is_group:
            cond.append(
                """exists (
                select name from `tabAccount` ac where ac.name = gle.account
                and ac.lft >= %s and ac.rgt <= %s
            )"""
                % (acc.lft, acc.rgt)
            )

            # If group and currency same as company,
            # always return balance based on debit and credit in company currency
            if acc.account_currency == frappe.get_cached_value("Company", acc.company, "default_currency"):
                in_account_currency = False
        else:
            cond.append("""gle.account = %s """ % (frappe.db.escape(account, percent=False),))

    if party_type and party:
        cond.append(
            """gle.party_type = %s and gle.party = %s """
            % (frappe.db.escape(party_type), frappe.db.escape(party, percent=False))
        )

    if company:
        cond.append("""gle.company = %s """ % (frappe.db.escape(company, percent=False)))

    if account or (party_type and party):
        if in_account_currency:
            select_field = "sum(debit_in_account_currency) - sum(credit_in_account_currency)"
        else:
            select_field = "sum(debit) - sum(credit)"
        bal = frappe.db.sql(
            """
            SELECT {0}
            FROM `tabGL Entry` gle
            WHERE {1}""".format(
                select_field, " and ".join(cond)
            )
        )[0][0]

        # if bal is None, return 0
        return flt(bal)


@frappe.whitelist()
def get_fiscal_year(
        date=None, fiscal_year=None, label="Date", verbose=1, company=None, as_dict=False, boolean=False, branch = None
):
    if company is None:
        company = frappe.get_cached_value("Branch", branch, 'company')

    fiscal_years = get_fiscal_years(
        date, fiscal_year, label, verbose, company, as_dict=as_dict, boolean=boolean
    )
    if boolean:
        return fiscal_years
    else:
        return fiscal_years[0]


def get_fiscal_years(
        transaction_date=None,
        fiscal_year=None,
        label="Date",
        verbose=1,
        company=None,
        as_dict=False,
        boolean=False,
):
    fiscal_years = frappe.cache().hget("fiscal_years", company) or []

    if not fiscal_years:
        # if year start date is 2012-04-01, year end date should be 2013-03-31 (hence subdate)
        FY = DocType("Fiscal Year")

        query = (
            frappe.qb.from_(FY)
            .select(FY.name, FY.year_start_date, FY.year_end_date)
            .where(FY.disabled == 0)
        )

        if fiscal_year:
            query = query.where(FY.name == fiscal_year)

        if company:
            FYC = DocType("Fiscal Year Company")
            query = query.where(
                ExistsCriterion(frappe.qb.from_(FYC).select(FYC.name).where(FYC.parent == FY.name)).negate()
                | ExistsCriterion(
                    frappe.qb.from_(FYC)
                    .select(FYC.company)
                    .where(FYC.parent == FY.name)
                    .where(FYC.company == company)
                )
            )

        query = query.orderby(FY.year_start_date, order=Order.desc)
        fiscal_years = query.run(as_dict=True)

        frappe.cache().hset("fiscal_years", company, fiscal_years)

    if not transaction_date and not fiscal_year:
        return fiscal_years

    if transaction_date:
        transaction_date = getdate(transaction_date)

    for fy in fiscal_years:
        matched = False
        if fiscal_year and fy.name == fiscal_year:
            matched = True

        if (
                transaction_date
                and getdate(fy.year_start_date) <= transaction_date
                and getdate(fy.year_end_date) >= transaction_date
        ):
            matched = True

        if matched:
            if as_dict:
                return (fy,)
            else:
                return ((fy.name, fy.year_start_date, fy.year_end_date),)

    error_msg = _("""{0} {1} is not in any active Fiscal Year""").format(
        label, formatdate(transaction_date)
    )
    if company:
        error_msg = _("""{0} for {1}""").format(error_msg, frappe.bold(company))

    if boolean:
        return False

    if verbose == 1:
        frappe.msgprint(error_msg)

    raise FiscalYearError(error_msg)


@frappe.whitelist()
def get_fiscal_year_filter_field(company=None):
    field = {"fieldtype": "Select", "options": [], "operator": "Between", "query_value": True}
    fiscal_years = get_fiscal_years(company=company)
    for fiscal_year in fiscal_years:
        field["options"].append(
            {
                "label": fiscal_year.name,
                "value": fiscal_year.name,
                "query_value": [
                    fiscal_year.year_start_date.strftime("%Y-%m-%d"),
                    fiscal_year.year_end_date.strftime("%Y-%m-%d"),
                ],
            }
        )
    return field


def validate_fiscal_year(date, fiscal_year, company, label="Date", doc=None):
    years = [f[0] for f in get_fiscal_years(date, label=_(label), company=company)]
    if fiscal_year not in years:
        if doc:
            doc.fiscal_year = years[0]
        else:
            throw(_("{0} '{1}' not in Fiscal Year {2}").format(label, formatdate(date), fiscal_year))


# update cost center
@frappe.whitelist()
def update_cost_center(docname, cost_center_name, cost_center_number, branch, merge):
    """
    Renames the document by adding the number as a prefix to the current name and updates
    all transaction where it was present.
    """
    validate_field_number("Cost Center", docname, cost_center_number, branch, "cost_center_number")

    if cost_center_number:
        frappe.db.set_value("Cost Center", docname, "cost_center_number", cost_center_number.strip())
    else:
        frappe.db.set_value("Cost Center", docname, "cost_center_number", "")

    frappe.db.set_value("Cost Center", docname, "cost_center_name", cost_center_name.strip())

    new_name = get_autoname_with_number(cost_center_number, cost_center_name, branch)
    if docname != new_name:
        frappe.rename_doc("Cost Center", docname, new_name, force=1, merge=merge)
        return new_name


# validate field number
def validate_field_number(doctype_name, docname, number_value, branch, field_name):
    """Validate if the number entered isn't already assigned to some other document."""
    if number_value:
        filters = {field_name: number_value, "name": ["!=", docname]}
        if branch:
            filters["branch"] = branch

        doctype_with_same_number = frappe.db.get_value(doctype_name, filters)

        if doctype_with_same_number:
            frappe.throw(
                _("{0} Number {1} is already used in {2} {3}").format(
                    doctype_name, number_value, doctype_name.lower(), doctype_with_same_number
                )
            )


def get_count_on(account, fieldname, date):
    cond = ["is_cancelled=0"]
    if date:
        cond.append("posting_date <= %s" % frappe.db.escape(cstr(date)))
    else:
        # get balance of all entries that exist
        date = nowdate()

    try:
        year_start_date = get_fiscal_year(date, verbose=0)[1]
    except FiscalYearError:
        if getdate(date) > getdate(nowdate()):
            # if fiscal year not found and the date is greater than today
            # get fiscal year for today's date and its corresponding year start date
            year_start_date = get_fiscal_year(nowdate(), verbose=1)[1]
        else:
            # this indicates that it is a date older than any existing fiscal year.
            # hence, assuming balance as 0.0
            return 0.0

    if account:
        acc = frappe.get_doc("Account", account)

        if not frappe.flags.ignore_account_permission:
            acc.check_permission("read")

        # for pl accounts, get balance within a fiscal year
        if acc.report_type == "Profit and Loss":
            cond.append(
                "posting_date >= '%s' and voucher_type != 'Period Closing Voucher'" % year_start_date
            )

        # different filter for group and ledger - improved performance
        if acc.is_group:
            cond.append(
                """exists (
                select name from `tabAccount` ac where ac.name = gle.account
                and ac.lft >= %s and ac.rgt <= %s
            )"""
                % (acc.lft, acc.rgt)
            )
        else:
            cond.append("""gle.account = %s """ % (frappe.db.escape(account, percent=False),))

        entries = frappe.db.sql(
            """
            SELECT name, posting_date, account, party_type, party,debit,credit,
                voucher_type, voucher_no, against_voucher_type, against_voucher
            FROM `tabGL Entry` gle
            WHERE {0}""".format(
                " and ".join(cond)
            ),
            as_dict=True,
        )

        count = 0
        for gle in entries:
            if fieldname not in ("invoiced_amount", "payables"):
                count += 1
            else:
                dr_or_cr = "debit" if fieldname == "invoiced_amount" else "credit"
                cr_or_dr = "credit" if fieldname == "invoiced_amount" else "debit"
                select_fields = (
                    "ifnull(sum(credit-debit),0)"
                    if fieldname == "invoiced_amount"
                    else "ifnull(sum(debit-credit),0)"
                )

                if (
                        (not gle.against_voucher)
                        or (gle.against_voucher_type in ["Sales Order", "Purchase Order"])
                        or (gle.against_voucher == gle.voucher_no and gle.get(dr_or_cr) > 0)
                ):
                    payment_amount = frappe.db.sql(
                        """
                        SELECT {0}
                        FROM `tabGL Entry` gle
                        WHERE docstatus < 2 and posting_date <= %(date)s and against_voucher = %(voucher_no)s
                        and party = %(party)s and name != %(name)s""".format(
                            select_fields
                        ),
                        {"date": date, "voucher_no": gle.voucher_no, "party": gle.party, "name": gle.name},
                    )[0][0]

                    outstanding_amount = flt(gle.get(dr_or_cr)) - flt(gle.get(cr_or_dr)) - payment_amount
                    currency_precision = get_currency_precision() or 2
                    if abs(flt(outstanding_amount)) > 0.1 / 10 ** currency_precision:
                        count += 1

        return count


def get_currency_precision():
    precision = cint(frappe.db.get_default("currency_precision"))
    if not precision:
        number_format = frappe.db.get_default("number_format") or "#,###.##"
        precision = get_number_format_info(number_format)[2]

    return precision


def _delete_gl_entries(voucher_type, voucher_no):
    frappe.db.sql(
        """delete from `tabGL Entry`
        where voucher_type=%s and voucher_no=%s""",
        (voucher_type, voucher_no),
    )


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


def sort_accounts(accounts, is_root=False, key="name"):
    """Sort root types as Asset, Liability, Equity, Income, Expense"""

    def compare_accounts(a, b):
        if re.split(r"\W+", a[key])[0].isdigit():
            # if chart of accounts is numbered, then sort by number
            return int(a[key] > b[key]) - int(a[key] < b[key])
        elif is_root:
            if a.report_type != b.report_type and a.report_type == "Balance Sheet":
                return -1
            if a.root_type != b.root_type and a.root_type == "Asset":
                return -1
            if a.root_type == "Liability" and b.root_type == "Equity":
                return -1
            if a.root_type == "Income" and b.root_type == "Expense":
                return -1
        else:
            # sort by key (number) or name
            return int(a[key] > b[key]) - int(a[key] < b[key])
        return 1

    accounts.sort(key=functools.cmp_to_key(compare_accounts))


def get_account_name(
        account_type=None, root_type=None, is_group=None, account_currency=None, company=None
):
    """return account based on matching conditions"""
    return frappe.db.get_value(
        "Account",
        {
            "account_type": account_type or "",
            "root_type": root_type or "",
            "is_group": is_group or 0,
            "account_currency": account_currency or frappe.defaults.get_defaults().currency,
            "company": company or frappe.defaults.get_defaults().company,
        },
        "name",
    )


@frappe.whitelist()
def get_companies():
    """get a list of companies based on permission"""
    return [d.name for d in frappe.get_list("Company", fields=["name"], order_by="name")]


@frappe.whitelist()
def get_account_balances(accounts, company):
    if isinstance(accounts, str):
        accounts = loads(accounts)

    if not accounts:
        return []

    company_currency = frappe.get_cached_value("Company", company, "default_currency")

    for account in accounts:
        account["company_currency"] = company_currency
        account["balance"] = flt(
            get_balance_on(account["value"], in_account_currency=False, company=company)
        )
        if account["account_currency"] and account["account_currency"] != company_currency:
            account["balance_in_account_currency"] = flt(get_balance_on(account["value"], company=company))

    return accounts


@frappe.whitelist()
def add_ac(args=None):
    from frappe.desk.treeview import make_tree_args

    if not args:
        args = frappe.local.form_dict

    args.doctype = "Account"
    args = make_tree_args(**args)

    ac = frappe.new_doc("Account")

    if args.get("ignore_permissions"):
        ac.flags.ignore_permissions = True
        args.pop("ignore_permissions")

    ac.update(args)

    if not ac.parent_account:
        ac.parent_account = args.get("parent")

    ac.old_parent = ""
    ac.freeze_account = "No"
    if cint(ac.get("is_root")):
        ac.parent_account = None
        ac.flags.ignore_mandatory = True

    ac.insert()

    return ac.name


@frappe.whitelist()
def add_cc(args=None):
    from frappe.desk.treeview import make_tree_args

    if not args:
        args = frappe.local.form_dict

    args.doctype = "Cost Center"
    args = make_tree_args(**args)

    if args.parent_cost_center == args.company:
        args.parent_cost_center = "{0} - {1}".format(
            args.parent_cost_center, frappe.get_cached_value("Company", args.company, "abbr")
        )

    cc = frappe.new_doc("Cost Center")
    cc.update(args)

    if not cc.parent_cost_center:
        cc.parent_cost_center = args.get("parent")

    cc.old_parent = ""
    cc.insert()
    return cc.name
