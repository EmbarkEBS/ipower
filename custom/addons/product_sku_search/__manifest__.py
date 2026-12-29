{
    'name': 'Product SKU Search',
    'version': '19.0.1.0.0',
    'category': 'Inventory/Product',
    'summary': 'Search products using custom SKU Code',
    'description': """
        Product SKU Search
        ==================
        Allows users to search products using
        the custom SKU Code field in Kanban
        and List views.
    """,
    'author': 'Embark Interactive Private Limited',
    'license': 'LGPL-3',
    'depends': [
        'product',
    ],
    'data': [
        'views/product_template_search.xml',
    ],
    'installable': True,
    'application': False,
}