{
    "name": "Supplier Default Taxes",
    "version": "19.0.1.0.0",
    "category": "Accounting/Accounting",
    "summary": "Apply company-specific supplier default sales and purchase taxes",
    "description": """
Supplier Default Taxes
=====================
Configure sales and purchase tax defaults per supplier and company.
The configured defaults override product taxes on sales and purchase
documents. When no applicable supplier default is configured, Odoo's
standard product/account tax logic is retained.
    """,
    "author": "Embark Interactive Private Limited",
    "license": "LGPL-3",
    "depends": ["account", "sale_management", "purchase"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/supplier_default_tax_views.xml",
        "views/res_partner_views.xml",
    ],
    "installable": True,
    "application": False,
}
