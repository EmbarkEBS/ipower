from odoo import models, fields


class ProductTemplate(models.Model):
    _inherit = "product.template"

    company_ids = fields.Many2many(
        comodel_name="res.company",
        relation="product_template_company_visibility_rel",
        column1="product_template_id",
        column2="company_id",
        string="Company Visibility",
        help=(
            "Select the companies that can access this product. "
            "When empty, the standard Odoo company restriction applies."
        ),
        check_company=True,
    )
