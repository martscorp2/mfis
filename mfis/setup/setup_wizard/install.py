from frappe.desk.page.setup_wizard.setup_wizard import add_all_roles_to

import frappe


def after_install(args=None):
    frappe.get_doc({"doctype": "Role", "role_name": "Credit Officer"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Credit Officer"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Credit Officer"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Employee"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Employee"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Employee"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Branch Manager"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Branch Manager"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Branch Manager"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Branch Operations Manager"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Branch Operations Manager"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Branch Operations Manager"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Branch Supervisor"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Branch Supervisor"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Branch Supervisor"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Accountant"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Accountant"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Accountant"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Agent"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Agent"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Agent"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Credit Manager"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Credit Manager"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Credit Manager"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Relationship Officer"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Relationship Officer"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Relationship Officer"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Sales Officer"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Sales Officer"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Sales Officer"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Supervisor"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Supervisor"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Supervisor"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Teller"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Role Profile", "role_profile": "Teller"}).insert(ignore_if_duplicate=True)
    frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Teller"}).insert(ignore_if_duplicate=True)

    frappe.get_doc({"doctype": "Role", "role_name": "Customer", "is_custom": 1}).insert(ignore_if_duplicate=True)
    # frappe.get_doc({"doctype": "Role Profile", "role_profile": "Customer"}).insert()
    # frappe.get_doc({"doctype": "Module Profile", "module_profile_name": "Customer"}).insert()

    add_company_to_session_defaults()
    add_all_roles_to("Administrator")
    add_app_name()
    frappe.db.commit()

    
def add_company_to_session_defaults():
    settings = frappe.get_single("Session Default Settings")
    settings.append("session_defaults", {"ref_doctype": "Branch"})
    settings.append("session_defaults", {"ref_doctype": "Fiscal Year"})
    settings.save()


def add_app_name():
    frappe.db.set_single_value("System Settings", "app_name", "MFIS")
