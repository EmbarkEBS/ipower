# -*- coding: utf-8 -*-

{
    "name": "Product Company Visibility",
    "version": "19.0.1.0.0",
    "category": "Inventory/Inventory",
    "summary": "Manage product visibility across multiple companies",
    "author": "Embark Interactive Private Limited",
    "license": "LGPL-3",

    "depends": [
        "product",
    ],

    "data": [
        "security/product_company_visibility_rules.xml",
        "views/product_template_views.xml",
    ],

    "installable": True,
    "application": False,
}