# Copyright (c) 2022, Abbey and contributors
# For license information, please see license.txt

# import frappe
# from frappe.model.document import Document
# import frappe

import frappe
import frappe.defaults
from frappe import _
from frappe.cache_manager import clear_defaults_cache
from frappe.contacts.address_and_contact import load_address_and_contact
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.desk.page.setup_wizard.setup_wizard import make_records
from frappe.utils import cint, formatdate, get_timestamp, today
from frappe.utils.nestedset import NestedSet, rebuild_tree


class Branch(NestedSet):
    def validate(self):
        self.update_default_account = False
        if self.is_new():
            self.update_default_account = False

        self.validate_abbr()
        # self.validate_default_accounts()
        # self.validate_currency()
        # self.validate_coa_input()
        self.check_country_change()
        # self.check_parent_changed()
        # self.set_chart_of_accounts()
        self.validate_parent_branch()

    @frappe.whitelist()
    def check_if_transactions_exist(self):
        exists = False
        for doctype in [
            "Saving Transaction",
            "Loan Transaction",
        ]:
            if frappe.db.sql(
                    """select name from `tab%s` where branch=%s and docstatus=1
						limit 1"""
                    % (doctype, "%s"),
                    self.name,
            ):
                exists = True
                break

        return exists

    def validate_abbr(self):
        if not self.abbr:
            self.abbr = "".join(c[0] for c in self.branch_name.split()).upper()

        self.abbr = self.abbr.strip()

        # if self.get('__islocal') and len(self.abbr) > 5:
        # 	frappe.throw(_("Abbreviation cannot have more than 5 characters"))

        if not self.abbr.strip():
            frappe.throw(_("Abbreviation is mandatory"))

        if frappe.db.sql(
                "select abbr from tabBranch where name!=%s and abbr=%s", (self.name, self.abbr)
        ):
            frappe.throw(_("Abbreviation already used for another branch"))

    def on_update(self):
        NestedSet.on_update(self)
        if not frappe.db.sql(
                """select name from tabAccount
                    where branch=%s and docstatus<2  and company=%s limit 1""",
                (self.name, self.get('company'))
        ):
            if not frappe.local.flags.ignore_chart_of_accounts and self.get("create_accounts", 0) == 1:
                frappe.flags.country_change = True
                self.create_default_accounts()

        if self.get('default_currency'):
            frappe.db.set_value("Currency", self.get('default_currency'), "enabled", 1)

        if not frappe.db.get_value("Cost Center", {"is_group": 0, "branch": self.name}):
            self.create_default_cost_center()

        if frappe.flags.parent_branch_changed:
            from frappe.utils.nestedset import rebuild_tree

            rebuild_tree("Branch", "parent_branch")

        frappe.clear_cache()

    def create_default_accounts(self):
        from mfis.accounts.doctype.account.chart_of_accounts.chart_of_accounts import create_charts

        frappe.local.flags.ignore_root_branch_validation = True
        create_charts(branch=self.name, company=self.get('company'), is_branch=True)

    def create_default_cost_center(self):
        cc_list = [
            {
                "cost_center_name": self.branch_name,
                "branch": self.name,
                "company": self.company,
                "is_group": 1,
                "parent_cost_center": None,
            },

        ]

        parent_cost_center = {
            "cost_center_name": self.branch_name,
            "branch": self.name,
            "company": self.company,
            "is_group": 1,
            "parent_cost_center": None,
        }

        parent_cost_center.update({"doctype": "Cost Center"})
        parent_cost_center_doc = frappe.get_doc(parent_cost_center)

        parent_cost_center_doc.insert(ignore_links=True,
                                      ignore_mandatory=True,
                                      ignore_permissions=True,
                                      ignore_if_duplicate=True)

        main_cc = {
            "doctype": "Cost Center",
            "cost_center_name": _("Main"),
            "branch": self.name,
            "company": self.company,
            "is_group": 0,
            "parent_cost_center": parent_cost_center_doc.name,
        }

        main_cc_doc = frappe.get_doc(main_cc)
        main_cc_doc.insert(ignore_links=True,
                           ignore_mandatory=True,
                           ignore_permissions=True,
                           ignore_if_duplicate=True)

        # for cc in cc_list:
        # 	cc.update({"doctype": "Cost Center"})
        # 	cc_doc = frappe.get_doc(cc)
        # 	cc_doc.flags.ignore_permissions = True
        #
        # 	# if cc.get("cost_center_name") == self.name:
        # 	cc_doc.flags.ignore_mandatory = True
        # 	cc_doc.insert(ignore_links=True)

        frappe.db.set(self, "cost_center", main_cc_doc.name)

    def check_country_change(self):
        frappe.flags.country_change = False

        if not self.is_new() and self.country != frappe.get_cached_value(
                "Branch", self.name, "country"
        ):
            frappe.flags.country_change = True

    def validate_parent_branch(self):
        if self.parent_branch:
            is_group = frappe.get_value("Branch", self.parent_branch, "is_group")

            if not is_group:
                frappe.throw(_("Parent Branch must be a group branch"))

    def set_default_accounts(self):
        pass

    def _set_default_account(self, fieldname, account_type):
        if self.get(fieldname):
            return

        account = frappe.db.get_value(
            "Account", {"account_type": account_type, "is_group": 0, "branch": self.name}
        )

        if account:
            self.db_set(fieldname, account)

    def after_rename(self, olddn, newdn, merge=False):
        frappe.db.set(self, "branch_name", newdn)

        frappe.db.sql(
            """update `tabDefaultValue` set defvalue=%s
			where defkey='Branch' and defvalue=%s""",
            (newdn, olddn),
        )

        clear_defaults_cache()

    def abbreviate(self):
        self.abbr = "".join(c[0].upper() for c in self.branch_name.split())

    def check_parent_changed(self):
        frappe.flags.parent_branch_changed = False

        if not self.is_new() and self.parent_branch != frappe.db.get_value(
                "Branch", self.name, "parent_branch"
        ):
            frappe.flags.parent_branch_changed = True


@frappe.whitelist()
def creat_accounts(branch):
    branch = frappe.get_cached_doc("Branch", branch)

    branch = branch.create_default_accounts()


def get_name_with_abbr(name, branch):
    branch_abbr = frappe.get_cached_value("Branch", branch, "abbr")
    parts = name.split(" - ")

    if parts[-1].lower() != branch_abbr.lower():
        parts.append(branch_abbr)

    return " - ".join(parts)


def get_children(doctype, parent=None, branch=None, is_root=False):
    if parent == None or parent == "All Branches":
        parent = ""

    return frappe.db.sql(
        """
		select
			name as value,
			is_group as expandable
		from
			`tab{doctype}` comp
		where
			ifnull(parent_branch, "")={parent}
		""".format(
            doctype=doctype, parent=frappe.db.escape(parent)
        ),
        as_dict=1,
    )


@frappe.whitelist()
def add_node():
    from frappe.desk.treeview import make_tree_args

    args = frappe.form_dict
    args = make_tree_args(**args)

    if args.parent_branch == "All Companies":
        args.parent_branch = None

    frappe.get_doc(args).insert()


@frappe.whitelist()
def create_transaction_deletion_request(branch):
    tdr = frappe.get_doc({"doctype": "Transaction Deletion Record", "branch": branch})
    tdr.insert()
    tdr.submit()
