{
    "name": "Product Cost Price History",
    "summary": "Audit every product cost price change by user and company",
    "version": "19.0.1.0.0",
    "category": "Inventory/Inventory",
    "author": "Embark Interactive Private Limited",
    "license": "LGPL-3",
    "depends": ["product", "stock", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "security/ir_rule.xml",
        "views/product_cost_price_history_views.xml",
        "views/product_template_views.xml",
    ],
    "installable": True,
    "application": False,
}
