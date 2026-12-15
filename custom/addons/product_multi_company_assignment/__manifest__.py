{
    "name": "Product Multi-Company Assignment",
    "version": "19.0.1.0.0",
    "category": "Inventory/Product",
    "summary": "Assign product templates to multiple companies",
    "description": '''
Allows a product template to be assigned to multiple companies.
Product visibility is restricted to the companies assigned to the template.
The standard company_id field is retained for Odoo compatibility.
''',
    "author": "Embark Interactive Private Limited",
    "license": "LGPL-3",
    "depends": ["product", "stock"],
    "data": [
        "security/product_company_rules.xml",
        "views/product_template_views.xml",
    ],
    "installable": True,
    "application": False,
}
