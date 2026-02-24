import frappe

@frappe.whitelist()
def create(loan=None):

    query_filters = {
        "loan": loan
    }

    repayments = []

    sql_query = """
    WITH outstanding AS ( 
        SELECT COALESCE((schedules.principal - schedules.principal_repaid_derived - schedules.principal_written_off_derived), 0) AS principal_outstanding, schedules.loan
        FROM `tabLoan  Repayment Schedules` as schedules
        GROUP BY schedules.loan
     )
    SELECT repayment.created_on as posting_date, repayment.amount, transaction.principal_repaid_derived as principal_repaid,
    transaction.interest_repaid_derived as interest_repaid, 
    transaction.penalties_repaid_derived as penalties_repaid,
    loan.principal_disbursed_derived as principal
    FROM `tabLoan Repayment` as repayment
    JOIN `tabLoan Transaction2` as transaction on repayment.transaction = transaction.name
    LEFT JOIN `tabLoan Application Plus` as loan on repayment.loan = loan.name
    WHERE repayment.docstatus = 1
    and repayment.loan = %(loan)s
    GROUP BY repayment.created_on
    ORDER BY posting_date
    
    """

    data = frappe.db.sql(sql_query, query_filters, as_dict=True)

    if len(data):
        total_repaid = 0

        for row in data:

            total_repaid += float(row["principal_repaid"])

            principal_outstanding = row["principal"] - total_repaid

            row["principal_outstanding"] = float(principal_outstanding)

        repayments = data

    return repayments
