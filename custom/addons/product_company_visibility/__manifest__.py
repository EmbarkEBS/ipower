# -*- coding: utf-8 -*-

{
    "name": "Product Company Visibility",
    "version": "19.0.1.0.0",
    "category": "Inventory/Inventory",
    "summary": "Restrict product visibility to assigned companies",
    "author": "Embark Interactive Private Limited",
    "license": "LGPL-3",

    "depends": [
        "product",
        "product_multi_company",
    ],

    "data": [
        "security/product_company_visibility_rules.xml",
        "views/product_template_views.xml",
    ],

    "installable": True,
    "application": False,
}