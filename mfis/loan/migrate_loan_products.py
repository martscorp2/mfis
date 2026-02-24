import frappe
from mfis.data_import import create_connection


def create_loan_product(product, company):
    doc = frappe.new_doc("Loan Product")
    product_name = product.get('name')
    doc.product_name = str(product_name).title()
    doc.company = company.name
    doc.default_principal = product.get("default_principal", 0)
    doc.minimum_principal = product.get("min_principal", 0)
    doc.maximum_principal = product.get("max_principal", 0)
    doc.default_loan_term = product.get("default_term", 1)
    doc.minimum_loan_term = product.get("min_term", 1)
    doc.maximum_loan_term = product.get("max_term", 1)

    repayment_freq_types = {
        "days": "Days",
        "weeks": "Weeks",
        "months": "Months",
        "month": "Months",
        "day": "Days",
        "week": "Weeks"
    }
    repayment_freq_type = repayment_freq_types[product.get("repayment_type")]
    doc.repayment_frequency_type = repayment_freq_type
    doc.repayment_frequency = product.get("repayment_frequency")
    doc.default_interest_rate = product.get('default_interest_rate')
    doc.minimum_interest_rate = product.get('min_interest_rate')
    doc.maximum_interest_rate = product.get('max_interest_rate')

    interest_types = {
        "month": "Month",
        "year": "Year"
    }
    interest_type = interest_types[product.get('interest_type')]
    doc.interest_per = interest_type
    doc.grace_on_principal_payment = product.get('grace_on_principal_payment')
    doc.amortization_method = "Equal Installments"
    loan_strategy = frappe.db.get_value("Loan Transaction Processing Strategy", {"strategy_name": "Principal,Interest,Penalties,Fees"}, "name")
    doc.loan_transaction_processing_strategy = loan_strategy
    doc.strategy_name = "Principal,Interest,Penalties,Fees",
    doc.active = 1
    short_name = frappe.utils.get_abbr(product_name, 4)
    doc.short_name = str(short_name).upper()
    doc.code = int(product.get("code"))
    doc.description = product.get("description")
    doc.external_number = product.get('id')
    doc.insert(ignore_links=True, ignore_mandatory=True, ignore_permissions=True, ignore_if_duplicate=True)
    frappe.db.commit()


def execute():
    companies = frappe.get_list("Company")

    connection = create_connection()

    mycursor = connection.cursor(dictionary=True)

    sql_query = """
    SELECT * from fgy_loan_types 
    where company_id = 1
    """
    mycursor.execute(sql_query)

    data = mycursor.fetchall()

    connection.close()

    for company in companies:
        for product in data:
            if frappe.db.exists("Loan Product", {"code": int(product.get("code"))}):
                continue
            create_loan_product(product, company)
