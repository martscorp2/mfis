from mfis.savings.migrate_saving_charg import execute as create_saving_charges, import_loan_charge


def execute():
    create_saving_charges()
    import_loan_charge()
