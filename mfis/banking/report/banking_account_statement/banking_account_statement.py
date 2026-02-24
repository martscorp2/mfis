import frappe
from frappe.utils import flt

def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data

def get_data(filters=None):
    conditions = ""
    conditions2 = conditions
    query_filters = {}

    dataemail = ""  # Define dataemail outside the if block

    if filters.from_date:
        conditions += "posting_date >= %(from_date)s"
        conditions2 += "posting_date >= %(from_date)s"
        query_filters["from_date"] = filters.from_date

    if filters.to_date:
        conditions += " AND posting_date <= %(to_date)s"
        conditions2 += " AND posting_date <= %(to_date)s"
        query_filters["to_date"] = filters.to_date

    if filters.account:
        query_filters["account"] = filters.account
        conditions += " AND (from_account = %(account)s OR account_name = %(account)s)"
        query2 = "SELECT user FROM `tabEmployee` WHERE account = %(acct)s"
        ownerdata = frappe.db.sql(query2, {"acct": filters.account}, as_dict=True)
        for data in ownerdata:
            dataemail = data["user"]

    query_filters["branch"] = filters.branch

    query = """
    SELECT 
        'Float Sell' AS type,
        name, 
        creation, 
        owner, 
        from_account,
        account_name,
        date,
        status,
        amount
    FROM 
        `tabFloat Sell`
    WHERE
        {conditions}
    UNION ALL
    SELECT 
        'Float Purchase' AS type,
        name, 
        creation, 
        owner, 
        from_account,
        account_name,
        date,
        status,
        amount
    FROM 
        `tabFloat Purchase`
    WHERE
        {conditions}
    UNION ALL
    SELECT 
        reference AS type,
        name, 
        creation, 
        owner,
        account,
        client_name AS account_name,
        posting_date AS date,
        status,
        amount
    FROM 
        `tabSaving Transaction`
    WHERE
        {conditions2} and owner=%(dataemail)s
    ORDER BY
        creation DESC
    """.format(conditions=conditions, conditions2=conditions2)

    data = frappe.db.sql(query, {"dataemail": dataemail, **query_filters}, as_dict=True)
    return data

def get_columns():
    return [
        {
            "fieldname": "type",
            "label": "Type",
            "fieldtype": "Data",
            "width": 170
        },
        {
            "fieldname": "name",
            "label": "Name",
            "fieldtype": "Data",
            "width": 150
        },
        {
            "fieldname": "creation",
            "label": "Creation",
            "fieldtype": "Datetime",
            "width": 150
        },
        {
            "fieldname": "owner",
            "label": "Owner",
            "fieldtype": "Link",
            "options": "User",
            "width": 150
        },
        {
            "fieldname": "from_account",
            "label": "From Account",
            "fieldtype": "Link",
            "options": "Account",
            "width": 150
        },
        {
            "fieldname": "account_name",
            "label": "Account Name",
            "fieldtype": "Data",
            "width": 150
        },
        {
            "fieldname": "amount",
            "label": "Amount",
            "fieldtype": "Currency",
            "options": "currency",
            "width": 150
        },
        {
            "fieldname": "date",
            "label": "Date",
            "fieldtype": "Datetime",
            "width": 150
        },
        {
            "fieldname": "status",
            "label": "Status",
            "fieldtype": "Data",
            "width": 100
        }
    ]
