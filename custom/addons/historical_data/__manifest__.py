{
    "name": "Historical Data",
    "summary": "Maintain standalone historical vendor bill records",
    "description": """
Historical Data
===============
Standalone historical vendor bill records. This module does not create
accounting entries or modify standard Odoo vendor bills.
    """,
    "version": "19.0.1.0.0",
    "category": "Accounting/Accounting",
    "author": "Embark Interactive Private Limited",
    "license": "LGPL-3",
    "depends": ["base"],
    "data": [
        "security/ir.model.access.csv",
        "security/historical_bill_rules.xml",
        "views/historical_bill_views.xml",
        "views/historical_data_menus.xml",
    ],
    "application": True,
    "installable": True,
}
