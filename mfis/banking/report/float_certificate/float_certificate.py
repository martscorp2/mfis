import frappe
from datetime import datetime

@frappe.whitelist(allow_guest=True)
def get_total_50note(keyword: str = None, from_date: str = None, to_date: str = None):
    note_types = [50, 100, 500, 1000, 2000, 5000, 10000, 20000, 50000]
    differences = {}
    user = get_phone_number("Employee", "user", filters={"account": keyword})

    date_conditions = ""
    if from_date:
        date_conditions += " AND ap.creation >= %(from_date)s"
    if to_date:
        date_conditions += " AND ap.creation <= %(to_date)s"

    for note_type in note_types:
        try:
            total_purchase_query = frappe.db.sql(f"""
                SELECT COALESCE(SUM(cd.qty), 0) AS total_value
                FROM `tabFloat Purchase` ap, `tabDenominations` cd 
                WHERE 
                ap.account_name = %(account_name)s
                AND cd.parent = ap.name
                AND cd.note = %(note_type)s
                {date_conditions}
            """, {
                "account_name": keyword,
                "note_type": note_type,
                "from_date": from_date,
                "to_date": to_date
            }, as_dict=True)

            total_sell_query = frappe.db.sql(f"""
                SELECT COALESCE(SUM(cd.qty), 0) AS total_value
                FROM `tabFloat Sell` ap, `tabDenominations` cd 
                WHERE 
                ap.from_account = %(account_name)s
                AND cd.parent = ap.name
                AND cd.note = %(note_type)s
                {date_conditions}
            """, {
                "account_name": keyword,
                "note_type": note_type,
                "from_date": from_date,
                "to_date": to_date
            }, as_dict=True)

            total_deposit_query = frappe.db.sql(f"""
                SELECT COALESCE(SUM(cd.qty), 0) AS total_value
                FROM `tabDeposit` ap, `tabDenominations` cd 
                WHERE 
                ap.modified_by = %(account_name)s
                AND cd.parent = ap.name
                AND cd.note = %(note_type)s
                {date_conditions}
            """, {
                "account_name": user,
                "note_type": note_type,
                "from_date": from_date,
                "to_date": to_date
            }, as_dict=True)

            total_withdrawal_query = frappe.db.sql(f"""
                SELECT COALESCE(SUM(cd.qty), 0) AS total_value
                FROM `tabWithdraw` ap, `tabDenominations` cd 
                WHERE 
                ap.modified_by = %(account_name)s
                AND cd.parent = ap.name
                AND cd.note = %(note_type)s
                {date_conditions}
            """, {
                "account_name": user,
                "note_type": note_type,
                "from_date": from_date,
                "to_date": to_date
            }, as_dict=True)

            total_purchase = total_purchase_query[0].get('total_value', 0) if total_purchase_query else 0
            total_sell = total_sell_query[0].get('total_value', 0) if total_sell_query else 0
            total_deposit = total_deposit_query[0].get('total_value', 0) if total_deposit_query else 0
            total_withdrawal = total_withdrawal_query[0].get('total_value', 0) if total_withdrawal_query else 0

            difference = (total_purchase + total_deposit) - (total_sell + total_withdrawal)
            differences[note_type] = difference

        except Exception as e:
            frappe.log_error(f"Error executing SQL for note_type {note_type} with account_name {keyword}: {str(e)}", "get_total_50note")

    return differences


def get_phone_number(table, column, filters):
    query = f"SELECT {column} FROM `tab{table}` WHERE account = %s"
    result = frappe.db.sql(query, filters['account'], as_dict=True)
    if result and result[0].get(column):
        return result[0][column]
    else:
        frappe.throw(f"Client with name {filters['account']} not found")


def get_user_details(account_name):
    query = """
        SELECT name, mobile, full_name as address
        FROM `tabEmployee`
        WHERE account = %s
    """
    result = frappe.db.sql(query, (account_name,), as_dict=True)
    if result:
        return result[0]  # Return the first matching record
    else:
        frappe.throw(f"User details for account {account_name} not found")


def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data


def get_data(filters=None):
    if not filters or not filters.account:
        frappe.throw("Account filter is required")
    
    account = filters.account
    from_date = filters.get("from_date")
    to_date = filters.get("to_date")
    total_values = get_total_50note(keyword=account, from_date=from_date, to_date=to_date)
    
    # Fetch user details
    user_details = get_user_details(account)
    
    data = []
    
    # Add header with Name, Phone, and Time of Generation in their own columns
    header = {
        "header_title": "Float Certificate",
        "name": f"Name: {user_details.get('address', '')}",
        "phone": f"Phone: {user_details.get('mobile', '')}",
        "address": f"Address: {user_details.get('address', '')}",
        "time_of_generation": f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    }
    
    data.append(header)
    
    # Add the note type and total value
    total_sum = 0  # Variable to hold the total sum for footer
    total_sum2 = 0 
    for note_type, total in total_values.items():
        data.append({
            "note_type": note_type,
            "total_value": total,
            "total_value2": total * note_type
        })
        total_sum += total  # Add up total values
        total_sum2 += total * note_type  # Add up total values
    
    # Add footer with total sum (Separate footer)
    footer = {
        "note_type": "Total",
        "total_value": total_sum,
        "total_value2": total_sum2,
        "time_of_generation": ""
    }
    
    data.append(footer)
    
    return data


def get_columns():
    return [
        {
            "fieldname": "note_type",
            "label": "Note Type",
            "fieldtype": "Data",
            "width": 150
        },
        {
            "fieldname": "total_value",
            "label": "Total Value",
            "fieldtype": "Float",
            "width": 150
        },
        {
            "fieldname": "total_value2",
            "label": "Total Value (Multiplied)",
            "fieldtype": "Float",
            "width": 150
        },
        {
            "fieldname": "name",
            "label": "Employee Name",
            "fieldtype": "Data",
            "width": 200
        },
        {
            "fieldname": "phone",
            "label": "Phone",
            "fieldtype": "Data",
            "width": 150
        }
        ,
        {
            "fieldname": "time_of_generation",
            "label": "Time of Generation",
            "fieldtype": "Data",
            "width": 200
        }
    ]
