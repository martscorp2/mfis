import frappe
from frappe.model.document import Document

import frappe


class LoanCharge(Document):
    pass


def get_charges(loan_product=None, charge_time_type_name=None, transaction_amount=0, refundable=0, branch=None, penalty=0):
    if loan_product is None and charge_time_type_name is None:
        frappe.throw("Please provide loan product or charge time type name")

    if not isinstance(charge_time_type_name, list):
        charge_time_type_name = [charge_time_type_name]

    amount = 0
    loan_charges = []

    for charge_time in charge_time_type_name:
        charge_time_type = frappe.db.get_value("Charge Time Type", filters={
            "type": "Loan",
            "charge_type_name": charge_time,
        })

        # frappe.throw(f"{charge_time_type}")

        if charge_time_type is None:
            continue

        transaction_amount = abs(float(transaction_amount))

        conditions = {
            "loan_product": loan_product,
            "charge_time_type": charge_time_type,
            "active": 1,
            "refundable": str(refundable),
            "branch": branch,
            "penalty": penalty
        }

        # charges = frappe.db.get_list("Loan Charge", filters=conditions, fields=[
        #     "amount",
        #     "charge_calculation_type",
        #     "charge_name",
        #     "charge",
        #     "min_cap",
        #     "max_cap",
        #     "penalty",
        #     "name"
        # ])
        query_cond = ""
        if refundable == 1:
            query_cond += " and charge.refundable = 1"

        charges = frappe.db.sql("""
                SELECT charge.amount as amount, charge_calculation_type, charge_name,
                charge.charge, charge.min_cap as min_cap, charge.max_cap as max_cap, 
                penalty, 
                account.name as account_name, charge.name as name,
                account.min_cap as branch_min_cap,
                account.max_cap as branch_max_cap,
                account.amount as branch_amount,
                account.active as branch_active
                FROM `tabLoan Charge` as charge
                LEFT JOIN `tabBranch Charge Account` as account on charge.name = account.parent
                LEFT JOIN `tabLoan Product Charge` as product_charge on charge.name = product_charge.charge
                WHERE product_charge.parent=%(loan_product)s
                and product_charge.parenttype='Loan Product'
                and charge.charge_time_type=%(charge_time_type)s    
                and charge.active=1
                and charge.penalty=%(penalty)s
                and account.parenttype='Loan Charge'
                and account.branch=%(branch)s
                and product_charge.branch=%(branch)s
                and account.active=1
                {query_cond}
                """.format(query_cond=query_cond), conditions, as_dict=True)

        if charges:
            for charge in charges:
                # min_cap = float(charge.min_cap)
                # max_cap = float(charge.max_cap)
                # charge_calculation_type = charge.charge_calculation_type
                # charge_amount = charge.amount

                min_cap = float(charge.branch_min_cap) if charge.branch_min_cap > 0 else float(charge.min_cap)
                max_cap = float(charge.branch_max_cap) if charge.branch_max_cap > 0 else float(charge.max_cap)
                charge_calculation_type = charge.charge_calculation_type
                charge_amount = float(charge.branch_amount) if charge.branch_amount > 0 else charge.amount

                # if min_cap > 0 and max_cap == 0:
                #     if transaction_amount < min_cap:
                #         continue
                # elif min_cap >= 0 and max_cap > 0:
                #     if transaction_amount < 0:
                #         continue
                #     if transaction_amount < min_cap:
                #         continue
                #     if transaction_amount > max_cap:
                #         continue

                if transaction_amount < 0:
                    continue

                if min_cap > 0 and transaction_amount < min_cap:
                    continue

                if max_cap > 0 and transaction_amount > max_cap:
                    continue

                amount, charge_fee_amount = calculate_charge_amount(amount, charge_amount, charge_calculation_type,
                                                                    transaction_amount)

                loan_charge = {
                    "charge": charge.name,
                    "charge_name": charge.charge_name,
                    "amount": charge_fee_amount
                }

                loan_charges.append(loan_charge)

    return amount, loan_charges


def calculate_charge_amount(amount, charge_amount, charge_calculation_type, transaction_amount=0.0):
    charge_fee_amount = 0

    if charge_calculation_type == 'Flat':
        charge_fee_amount = float(charge_amount)
        amount += charge_fee_amount
    elif charge_calculation_type == "Percentage":
        charge_fee_amount = (float(charge_amount) / 100) * transaction_amount
        amount += charge_fee_amount

    return amount, charge_fee_amount
