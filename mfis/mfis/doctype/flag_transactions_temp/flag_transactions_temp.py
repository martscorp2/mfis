import frappe
from frappe.model.document import Document
from frappe.utils import getdate, nowdate
from datetime import timedelta
class FlagTransactionsTemp(Document):

    def on_submit(self):
        account = self.account
        today = getdate(nowdate())
        yesterday = add_days(today, -1)

        # ------------------------------
        # Step 1: Validate Saving Transaction
        # ------------------------------
        transaction = frappe.db.get_value(
            "Saving Transaction",
            {"name": account},
            ["name", "flagged"],
            as_dict=True
        )

        if transaction:
            creation_date = getdate(transaction.creation)
            if creation_date < yesterday:
                frappe.throw(
                    f"❌ Withdraw {transaction.name} was created two days ago or earlier. "
                    "Only withdrawals created today or yesterday can be flagged."
                )

  
        if int(transaction.flagged or 0) == 1:
            frappe.throw(f"Saving Transaction {account} is already flagged.")

        frappe.db.set_value("Saving Transaction", account, "flagged", 1)

        # ------------------------------
        # Step 2: Check Deposit
        # ------------------------------
        deposit = frappe.db.get_value(
            "Deposit",
            {"savings_id": account},
            ["name", "flagged"],
            as_dict=True
        )

        if deposit:
            today = getdate(nowdate())
            creation_date = getdate(deposit.creation)

            # normal allowed limit = yesterday
            allowed_from = today - timedelta(days=1)

            # if today is Monday, allow Saturday too
            if today.strftime("%A") == "Monday":
                allowed_from = today - timedelta(days=2)

            if creation_date < allowed_from:
                frappe.throw(
                    f"❌ Deposit {deposit.name} was created two days ago or earlier. "
                    "Only deposits created today or yesterday can be flagged."
                )

            if int(deposit.flagged or 0) == 1:
                frappe.throw(f"Deposit {deposit.name} (savings_id {account}) is already flagged.")

            frappe.db.set_value("Deposit", deposit.name, "flagged", 1)
            frappe.db.set_value("Saving Transaction",{"deposit": deposit.name},"flagged",1)
            frappe.msgprint(f"Deposit {deposit.name} flagged successfully.")
            return

        # ------------------------------
        # Step 3: Check Withdraw
        # ------------------------------
        withdraw = frappe.db.get_value(
            "Withdraw",
            {"transaction": account},
            ["name", "flagged"],
            as_dict=True
        )

        if withdraw:
            creation_date = getdate(withdraw.creation)
            if creation_date < yesterday:
                frappe.throw(
                    f"❌ Withdraw {withdraw.name} was created two days ago or earlier. "
                    "Only withdrawals created today or yesterday can be flagged."
                )
            if int(withdraw.flagged or 0) == 1:
                frappe.throw(f"Withdraw {withdraw.name} (transaction {account}) is already flagged.")

            frappe.db.set_value("Withdraw", withdraw.name, "flagged", 1)
            frappe.msgprint(f"Withdraw {withdraw.name} flagged successfully.")
            return

        # ------------------------------
        # Step 4: Nothing found
        # ------------------------------
        frappe.throw(f"No Deposit or Withdraw found linked to Saving Transaction {account}.")
