# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
from frappe import _
from frappe.cache_manager import clear_defaults_cache
from frappe.contacts.address_and_contact import load_address_and_contact
import frappe
from frappe.utils.nestedset import NestedSet
from mfis.accounts.doctype.account.account import get_account_currency


class Company(NestedSet):
    nsm_parent_field = "parent_company"

    def onload(self):
        load_address_and_contact(self, "company")

    @frappe.whitelist()
    def check_if_transactions_exist(self):
        exists = False
        for doctype in [
            "Saving Transaction",
            "Loan Transaction",
        ]:
            if frappe.db.sql(
                    """select name from `tab%s` where company=%s and docstatus=1
						limit 1"""
                    % (doctype, "%s"),
                    self.name,
            ):
                exists = True
                break

        return exists

    def validate(self):
        self.update_default_account = False
        if self.is_new():
            self.update_default_account = True

        self.validate_abbr()
        # self.validate_default_accounts()
        # self.validate_currency()
        self.validate_coa_input()
        self.check_country_change()
        self.check_parent_changed()
        self.set_chart_of_accounts()
        self.validate_parent_company()

    def validate_abbr(self):
        if not self.abbr:
            self.abbr = "".join(c[0] for c in self.company_name.split()).upper()

        self.abbr = self.abbr.strip()

        if not self.abbr.strip():
            frappe.throw(_("Abbreviation is mandatory"))

        if frappe.db.sql(
                "select abbr from tabCompany where name!=%s and abbr=%s", (self.name, self.abbr)
        ):
            frappe.throw(_("Abbreviation already used for another company"))

    def validate_default_accounts(self):
        accounts = [
            ["Default Bank Account", "default_bank_account"],
            ["Default Cash Account", "default_cash_account"],
            ["Default Receivable Account", "default_receivable_account"],
            ["Default Payable Account", "default_payable_account"],
            ["Default Expense Account", "default_expense_account"],
            ["Default Income Account", "default_income_account"],
        ]

        for account in accounts:
            if self.get(account[1]):
                for_company = frappe.db.get_value("Account", self.get(account[1]), "company")
                if for_company != self.name:
                    frappe.throw(
                        _("Account {0} does not belong to company: {1}").format(self.get(account[1]), self.name)
                    )

                if get_account_currency(self.get(account[1])) != self.default_currency:
                    error_message = _(
                        "{0} currency must be same as company's default currency. Please select another account."
                    ).format(frappe.bold(account[0]))
                    frappe.throw(error_message)

    def validate_currency(self):
        if self.is_new():
            return
        self.previous_default_currency = frappe.get_cached_value(
            "Company", self.name, "default_currency"
        )
        if (
                self.default_currency
                and self.previous_default_currency
                and self.default_currency != self.previous_default_currency
                and self.check_if_transactions_exist()
        ):
            frappe.throw(
                _(
                    "Cannot change company's default currency, because there are existing transactions. Transactions must be cancelled to change the default currency."
                )
            )

    def on_update(self):
        NestedSet.on_update(self)
        if not frappe.db.sql(
                """select name from tabAccount
					where company=%s and docstatus<2 limit 1""",
                self.name,
        ):
            if not frappe.local.flags.ignore_chart_of_accounts:
                frappe.flags.country_change = True
                self.create_default_accounts()

        if not frappe.db.get_value("Cost Center", {"is_group": 0, "company": self.name}):
            self.create_default_cost_center()

        if self.default_currency:
            frappe.db.set_value("Currency", self.default_currency, "enabled", 1)

        if frappe.flags.parent_company_changed:
            from frappe.utils.nestedset import rebuild_tree

            rebuild_tree("Company", "parent_company")

        frappe.clear_cache()

    def create_default_accounts(self):
        from mfis.accounts.doctype.account.chart_of_accounts.chart_of_accounts import create_charts

        frappe.local.flags.ignore_root_branch_validation = True
        create_charts(self.name, self.chart_of_accounts, self.existing_company)

    def validate_coa_input(self):
        if self.create_chart_of_accounts_based_on == "Existing Company":
            self.chart_of_accounts = None
            if not self.existing_company:
                frappe.throw(_("Please select Existing Company for creating Chart of Accounts"))

        else:
            self.existing_company = None
            self.create_chart_of_accounts_based_on = "Standard Template"
            if not self.chart_of_accounts:
                self.chart_of_accounts = "Standard"

    def check_country_change(self):
        frappe.flags.country_change = False

        if not self.is_new() and self.country != frappe.get_cached_value(
                "Company", self.name, "country"
        ):
            frappe.flags.country_change = True

    def set_chart_of_accounts(self):
        """If parent company is set, chart of accounts will be based on that company"""
        if self.parent_company:
            self.create_chart_of_accounts_based_on = "Existing Company"
            self.existing_company = self.parent_company

    def validate_parent_company(self):
        if self.parent_company:
            is_group = frappe.get_value("Company", self.parent_company, "is_group")

            if not is_group:
                frappe.throw(_("Parent Company must be a group company"))

    def set_default_accounts(self):
        default_accounts = {
            "default_cash_account": "Cash",
            "default_bank_account": "Bank"
        }

        if self.update_default_account:
            for default_account in default_accounts:
                self._set_default_account(default_account, default_accounts.get(default_account))

        if not self.default_income_account:
            income_account = frappe.db.get_value(
                "Account", {"account_name": _("Sales"), "company": self.name, "is_group": 0}
            )

            if not income_account:
                income_account = frappe.db.get_value(
                    "Account", {"account_name": _("Sales Account"), "company": self.name}
                )

            self.db_set("default_income_account", income_account)

        if not self.default_payable_account:
            self.db_set("default_payable_account", self.default_payable_account)

        if not self.write_off_account:
            write_off_acct = frappe.db.get_value(
                "Account", {"account_name": _("Write Off"), "company": self.name, "is_group": 0}
            )

            self.db_set("write_off_account", write_off_acct)

        if not self.exchange_gain_loss_account:
            exchange_gain_loss_acct = frappe.db.get_value(
                "Account", {"account_name": _("Exchange Gain/Loss"), "company": self.name, "is_group": 0}
            )

            self.db_set("exchange_gain_loss_account", exchange_gain_loss_acct)

        if not self.disposal_account:
            disposal_acct = frappe.db.get_value(
                "Account",
                {"account_name": _("Gain/Loss on Asset Disposal"), "company": self.name, "is_group": 0},
            )

            self.db_set("disposal_account", disposal_acct)

    def _set_default_account(self, fieldname, account_type):
        if self.get(fieldname):
            return

        account = frappe.db.get_value(
            "Account", {"account_type": account_type, "is_group": 0, "company": self.name}
        )

        if account:
            self.db_set(fieldname, account)

    def create_default_cost_center(self):
        cc_list = [
            {
                "cost_center_name": self.name,
                "company": self.name,
                "is_group": 1,
                "parent_cost_center": None,
            },
            {
                "cost_center_name": _("Main"),
                "company": self.name,
                "is_group": 0,
                "parent_cost_center": self.name + " - " + self.abbr,
            },
        ]
        for cc in cc_list:
            cc.update({"doctype": "Cost Center"})
            cc_doc = frappe.get_doc(cc)
            cc_doc.flags.ignore_permissions = True

            if cc.get("cost_center_name") == self.name:
                cc_doc.flags.ignore_mandatory = True
            cc_doc.insert(ignore_links=True)

        self.db_set("cost_center", _("Main") + " - " + self.abbr)
        self.db_set("round_off_cost_center", _("Main") + " - " + self.abbr)
        # self.db_set("depreciation_cost_center", _("Main") + " - " + self.abbr)

    def after_rename(self, olddn, newdn, merge=False):
        self.db_set("company_name", newdn)

        frappe.db.sql(
            """update `tabDefaultValue` set defvalue=%s
            where defkey='Company' and defvalue=%s""",
            (newdn, olddn),
        )

        clear_defaults_cache()

    def abbreviate(self):
        self.abbr = "".join(c[0].upper() for c in self.company_name.split())

    def on_trash(self):
        """
        Trash accounts and cost centers for this company if no gl entry exists
        """
        NestedSet.validate_if_child_exists(self)
        frappe.utils.nestedset.update_nsm(self)

        rec = frappe.db.sql("SELECT name from `tabGL Entry` where company = %s", self.name)
        if not rec:

            for doctype in ["Account", "Cost Center", "Party Account"]:
                frappe.db.sql("delete from `tab{0}` where company = %s".format(doctype), self.name)

        frappe.defaults.clear_default("company", value=self.name)

        # reset default company
        frappe.db.sql(
            """update `tabSingles` set value=''
            where doctype='Global Defaults' and field='default_company'
            and value=%s""",
            self.name,
        )

        # reset default company
        frappe.db.sql(
            """update `tabSingles` set value=''
            where doctype='Chart of Accounts Importer' and field='company'
            and value=%s""",
            self.name,
        )

        frappe.db.sql("delete from tabEmployee where company=%s", self.name)

    def check_parent_changed(self):
        frappe.flags.parent_company_changed = False

        if not self.is_new() and self.parent_company != frappe.db.get_value(
                "Company", self.name, "parent_company"
        ):
            frappe.flags.parent_company_changed = True


def get_name_with_abbr(name, company):
    company_abbr = frappe.get_cached_value("Company", company, "abbr")
    parts = name.split(" - ")

    if parts[-1].lower() != company_abbr.lower():
        parts.append(company_abbr)

    return " - ".join(parts)


def install_country_fixtures(company, country):
    try:
        module_name = f"erpnext.regional.{frappe.scrub(country)}.setup.setup"
        frappe.get_attr(module_name)(company, False)
    except ImportError:
        pass
    except Exception:
        frappe.log_error("Unable to set country fixtures")
        frappe.throw(
            _("Failed to setup defaults for country {0}. Please contact support.").format(
                frappe.bold(country)
            )
        )

@frappe.whitelist()
def get_children(doctype, parent=None, company=None, is_root=False):
    if parent == None or parent == "All Companies":
        parent = ""

    return frappe.db.sql(
        """
        select
            name as value,
            is_group as expandable
        from
            `tabCompany` comp
        where
            ifnull(parent_company, "")={parent}
        """.format(
            parent=frappe.db.escape(parent)
        ),
        as_dict=1,
    )


@frappe.whitelist()
def add_node():
    from frappe.desk.treeview import make_tree_args

    args = frappe.form_dict
    args = make_tree_args(**args)

    if args.parent_company == "All Companies":
        args.parent_company = None

    frappe.get_doc(args).insert()


# def get_all_transactions_annual_history(company):
#     out = {}
#
#     items = frappe.db.sql(
#         """
#         select transaction_date, count(*) as count
#
#         from (
#             select name, transaction_date, company
#             from `tabQuotation`
#
#             UNION ALL
#
#             select name, transaction_date, company
#             from `tabSales Order`
#
#             UNION ALL
#
#             select name, posting_date as transaction_date, company
#             from `tabDelivery Note`
#
#             UNION ALL
#
#             select name, posting_date as transaction_date, company
#             from `tabSales Invoice`
#
#             UNION ALL
#
#             select name, creation as transaction_date, company
#             from `tabIssue`
#
#             UNION ALL
#
#             select name, creation as transaction_date, company
#             from `tabProject`
#         ) t
#
#         where
#             company=%s
#             and
#             transaction_date > date_sub(curdate(), interval 1 year)
#
#         group by
#             transaction_date
#             """,
#         (company),
#         as_dict=True,
#     )
#
#     for d in items:
#         timestamp = get_timestamp(d["transaction_date"])
#         out.update({timestamp: d["count"]})
#
#     return out


# def get_timeline_data(doctype, name):
#     """returns timeline data based on linked records in dashboard"""
#     out = {}
#     date_to_value_dict = {}
#
#     history = frappe.get_cached_value("Company", name, "transactions_annual_history")
#
#     try:
#         date_to_value_dict = json.loads(history) if history and "{" in history else None
#     except ValueError:
#         date_to_value_dict = None
#
#     if date_to_value_dict is None:
#         update_transactions_annual_history(name, True)
#         history = frappe.get_cached_value("Company", name, "transactions_annual_history")
#         return json.loads(history) if history and "{" in history else {}
#
#     return date_to_value_dict


@frappe.whitelist()
def get_default_company_address(name, sort_key="is_primary_address", existing_address=None):
    if sort_key not in ["is_shipping_address", "is_primary_address"]:
        return None

    out = frappe.db.sql(
        """ SELECT
            addr.name, addr.%s
        FROM
            `tabAddress` addr, `tabDynamic Link` dl
        WHERE
            dl.parent = addr.name and dl.link_doctype = 'Company' and
            dl.link_name = %s and ifnull(addr.disabled, 0) = 0
        """
        % (sort_key, "%s"),
        (name),
    )  # nosec

    if existing_address:
        if existing_address in [d[0] for d in out]:
            return existing_address

    if out:
        return max(out, key=lambda x: x[1])[0]  # find max by sort_key
    else:
        return None


@frappe.whitelist()
def create_transaction_deletion_request(company):
    tdr = frappe.get_doc({"doctype": "Transaction Deletion Record", "company": company})
    tdr.insert()
    tdr.submit()
