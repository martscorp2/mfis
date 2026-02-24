import frappe


def get_accounting_rule(transaction_type_of="Saving Transaction Type",
                        saving_product=None,
                        loan_product=None,
                        transaction_type=None,
                        saving_charge=None,
                        loan_charge=None,
                        is_loan_deposit=0,
                        branch=None,
                        is_inter_branch=0,
                        inter_branch=False
                        ):
    if transaction_type_of in ["Saving Transaction Type", "Loan Transaction Type"]:
        accounting_rules = []
        if transaction_type_of == "Saving Transaction Type":

            savings_conditions = {
                "saving_product": saving_product,
                "transaction_type": transaction_type,
                "disabled": 0,
                "transaction_type_of": transaction_type_of,
                "branch": branch,
                "is_inter_branch": is_inter_branch
            }

            loan_conditions = {
                "loan_product": loan_product,
                "transaction_type": transaction_type,
                "disabled": 0,
                "transaction_type_of": transaction_type_of,
                "saving_product": saving_product,
                "branch": branch,
                "is_inter_branch": is_inter_branch
            }

            if saving_charge is not None:
                savings_conditions['saving_charge'] = saving_charge

            if loan_charge is not None:
                loan_conditions['loan_charge'] = loan_charge

                savings_conditions = loan_conditions

            accounting_rules = frappe.db.get_list("Accounting Rule", filters=savings_conditions)

        if transaction_type_of == "Loan Transaction Type":
            loan_conditions = {
                "loan_product": loan_product,
                "transaction_type": transaction_type,
                "disabled": 0,
                "transaction_type_of": transaction_type_of,
                # "saving_product": saving_product,
                "branch": branch,
                "is_inter_branch": is_inter_branch
            }

            if loan_charge is None:
                accounting_rules = frappe.db.get_all("Accounting Rule", filters=loan_conditions)

        rules = []

        if len(accounting_rules) > 0:
            for accounting_rule in accounting_rules:
                doc = frappe.get_doc("Accounting Rule", accounting_rule)

                if doc:
                    accounts = doc.accounts
                    if len(accounts) > 1:
                        for account in accounts:
                            coa_account = account.account
                            if account.is_user_account == 1:
                                user = frappe.session.user
                                user_account = frappe.db.get_value("Employee", {
                                    "user": user
                                }, "coa_account")

                                if user_account:
                                    coa_account = user_account

                                if is_loan_deposit == 1:
                                    coa_account = frappe.db.get_value("Loan Product Accounts", {
                                        "loan_product": loan_product,
                                        "branch": branch
                                    }, 'fund_source')

                                    if coa_account is None:
                                        frappe.throw("Please add loan fund account")

                            if is_inter_branch == 1:
                                if inter_branch is True:
                                    if account.branch == "Transaction":
                                        continue

                                    if account.cash == 1:
                                        continue

                                elif inter_branch is False:
                                    if account.branch == "Account":
                                        continue

                                    if account.client_account == 1:
                                        continue


                            if account.entry_type == "credit":
                                rules.append(frappe._dict({
                                    "account": coa_account,
                                    "credit": 0,
                                    "is_overdraft": doc.is_overdraft,
                                    "detail": account.detail,
                                    "branch": account.branch or None
                                }))

                            if account.entry_type == "debit":
                                rules.append(frappe._dict({
                                    "account": coa_account,
                                    "debit": 0,
                                    "is_overdraft": doc.is_overdraft,
                                    "detail": account.detail,
                                    "branch": account.branch or None
                                }))

            return rules
