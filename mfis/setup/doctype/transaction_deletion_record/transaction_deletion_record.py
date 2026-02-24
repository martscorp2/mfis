# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt
from frappe import _, qb
from frappe.desk.notifications import clear_notifications
import frappe
from frappe.model.document import Document
from frappe.utils import create_batch, cint


class TransactionDeletionRecord(Document):
	def __init__(self, *args, **kwargs):
		super(TransactionDeletionRecord, self).__init__(*args, **kwargs)
		self.batch_size = 5000

	def validate(self):
		frappe.only_for("System Manager")
		# frappe.get_meta()
		self.validate_doctypes_to_be_ignored()


	def validate_doctypes_to_be_ignored(self):
		doctypes_to_be_ignored_list = get_doctypes_to_be_ignored()
		for doctype in self.doctypes_to_be_ignored:
			if doctype.doctype_name not in doctypes_to_be_ignored_list:
				frappe.throw(
					_(
						"DocTypes should not be added manually to the 'Excluded DocTypes' table. You are only allowed to remove entries from it."
					),
					title=_("Not Allowed"),
				)

	def before_submit(self):
		if not self.doctypes_to_be_ignored:
			self.populate_doctypes_to_be_ignored_table()

		self.delete_bins()
		self.delete_lead_addresses()
		self.reset_branch_values()
		clear_notifications()
		self.delete_branch_transactions()

	def populate_doctypes_to_be_ignored_table(self):
		doctypes_to_be_ignored_list = get_doctypes_to_be_ignored()
		for doctype in doctypes_to_be_ignored_list:
			self.append("doctypes_to_be_ignored", {"doctype_name": doctype})

	def delete_bins(self):
		pass

	def delete_lead_addresses(self):
		pass

	def reset_branch_values(self):
		pass

	def delete_branch_transactions(self):
		doctypes_to_be_ignored_list = self.get_doctypes_to_be_ignored_list()
		docfields = self.get_doctypes_with_branch_field(doctypes_to_be_ignored_list)

		tables = self.get_all_child_doctypes()
		for docfield in docfields:
			if docfield["parent"] != self.doctype:
				no_of_docs = self.get_number_of_docs_linked_with_specified_branch(
					docfield["parent"], docfield["fieldname"]
				)

				if no_of_docs > 0:
					self.delete_version_log(docfield["parent"], docfield["fieldname"])
					self.delete_communications(docfield["parent"], docfield["fieldname"])
					self.populate_doctypes_table(tables, docfield["parent"], no_of_docs)

					self.delete_child_tables(docfield["parent"], docfield["fieldname"])
					self.delete_docs_linked_with_specified_branch(docfield["parent"], docfield["fieldname"])

					naming_series = frappe.db.get_value("DocType", docfield["parent"], "autoname")
					if naming_series:
						if "#" in naming_series:
							self.update_naming_series(naming_series, docfield["parent"])

	def get_doctypes_to_be_ignored_list(self):
		singles = frappe.get_all("DocType", filters={"issingle": 1}, pluck="name")
		doctypes_to_be_ignored_list = singles
		for doctype in self.doctypes_to_be_ignored:
			doctypes_to_be_ignored_list.append(doctype.doctype_name)

		return doctypes_to_be_ignored_list

	def get_doctypes_with_branch_field(self, doctypes_to_be_ignored_list):
		docfields = frappe.get_all(
			"DocField",
			filters={
				"fieldtype": "Link",
				"options": "Branch",
				"parent": ["not in", doctypes_to_be_ignored_list],
			},
			fields=["parent", "fieldname"],
		)

		return docfields

	def get_all_child_doctypes(self):
		return frappe.get_all("DocType", filters={"istable": 1}, pluck="name")

	def get_number_of_docs_linked_with_specified_branch(self, doctype, branch_fieldname):
		return frappe.db.count(doctype, {branch_fieldname: self.branch})

	def populate_doctypes_table(self, tables, doctype, no_of_docs):
		if doctype not in tables:
			self.append("doctypes", {"doctype_name": doctype, "no_of_docs": no_of_docs})

	def delete_child_tables(self, doctype, branch_fieldname):
		parent_docs_to_be_deleted = frappe.get_all(
			doctype, {branch_fieldname: self.branch}, pluck="name"
		)

		child_tables = frappe.get_all(
			"DocField", filters={"fieldtype": "Table", "parent": doctype}, pluck="options"
		)

		for batch in create_batch(parent_docs_to_be_deleted, self.batch_size):
			for table in child_tables:
				frappe.db.delete(table, {"parent": ["in", batch]})

	def delete_docs_linked_with_specified_branch(self, doctype, branch_fieldname):
		frappe.db.delete(doctype, {branch_fieldname: self.branch})

	def update_naming_series(self, naming_series, doctype_name):
		if "." in naming_series:
			prefix, hashes = naming_series.rsplit(".", 1)
		else:
			prefix, hashes = naming_series.rsplit("{", 1)
		last = frappe.db.sql(
			"""select max(name) from `tab{0}`
                        where name like %s""".format(
				doctype_name
			),
			prefix + "%",
		)
		if last and last[0][0]:
			last = cint(last[0][0].replace(prefix, ""))
		else:
			last = 0

		frappe.db.sql("""update `tabSeries` set current = %s where name=%s""", (last, prefix))

	def delete_version_log(self, doctype, branch_fieldname):
		dt = qb.DocType(doctype)
		names = qb.from_(dt).select(dt.name).where(dt[branch_fieldname] == self.branch).run(as_list=1)
		names = [x[0] for x in names]

		if names:
			versions = qb.DocType("Version")
			for batch in create_batch(names, self.batch_size):
				qb.from_(versions).delete().where(
					(versions.ref_doctype == doctype) & (versions.docname.isin(batch))
				).run()

	def delete_communications(self, doctype, branch_fieldname):
		reference_docs = frappe.get_all(doctype, filters={branch_fieldname: self.branch})
		reference_doc_names = [r.name for r in reference_docs]

		communications = frappe.get_all(
			"Communication",
			filters={"reference_doctype": doctype, "reference_name": ["in", reference_doc_names]},
		)
		communication_names = [c.name for c in communications]

		for batch in create_batch(communication_names, self.batch_size):
			frappe.delete_doc("Communication", batch, ignore_permissions=True)


@frappe.whitelist()
def get_doctypes_to_be_ignored():
	doctypes_to_be_ignored = [
		"Account",
		"Branch",
		"Accounting Rule",
		"Fiscal Year",
		"Cost Center",
		"Banking Account",
		"Workflow",
		"Charge",
		"Charge Time Type",
		"Savings Account",
		"Group",
		"Saving Product",
		"Saving Product Accounts",
		"Saving Charge Accounts",
		"Saving Product Charge",
		"Branch Charge Account",
		"Saving Portifolio",
		"Savings Charges",
		"Account Hold",
		"Account Representative",
		"Lockin Period Cycle",
		"Client",
		"Loan",
		"Loan Product Accounts",
		"Holiday",
		"Loan  Repayment Schedules",
		"Loan Application",
		"Loan Charge",
		"Fiscal Year Branch",
		"Accounting Period",
		"Employee",
	]

	doctypes_to_be_ignored.extend(frappe.get_hooks("branch_data_to_be_ignored") or [])

	return doctypes_to_be_ignored
