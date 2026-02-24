# Copyright (c) 2023, Abbey and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document
import frappe

class MessageLog(Document):
	pass



def send_message(**kwargs):

	if kwargs.get('message_type') not in ["SMS", "email"]:
		return

	doc = frappe.get_doc({
		"doctype": "Message Log",
		"transaction": kwargs.get('transaction'),
		"type": kwargs.get('message_type'),
		"message": kwargs.get("message"),
		"phone_number": kwargs.get("phone_number"),
		"client": kwargs.get('client')
	})

	doc.save()