import frappe

from mfis.savings.migrate_saving_products import execute as create_products


def execute():
    create_products()
