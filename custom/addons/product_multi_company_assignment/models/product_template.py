from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    company_ids = fields.Many2many(
        comodel_name="res.company",
        relation="product_template_company_rel",
        column1="product_tmpl_id",
        column2="company_id",
        string="Available in Companies",
        help="Only users with one of these companies active can access this product.",
        default=lambda self: [(6, 0, [self.env.company.id])],
        tracking=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        allowed_company_ids = set(self.env.companies.ids)
        for vals in vals_list:
            selected = vals.get("company_ids")
            if selected:
                # Validate the resulting Many2many set using the commands supplied.
                commands = selected
                if commands and all(isinstance(command, (list, tuple)) for command in commands):
                    selected_ids = set()
                    for command in commands:
                        if command[0] == 6:
                            selected_ids = set(command[2])
                        elif command[0] == 4:
                            selected_ids.add(command[1])
                        elif command[0] == 3:
                            selected_ids.discard(command[1])
                    if selected_ids and not selected_ids.issubset(allowed_company_ids):
                        raise ValidationError(_("You can assign a product only to companies you are allowed to access."))
            else:
                vals["company_ids"] = [(6, 0, [self.env.company.id])]

            # A shared product must pass Odoo's standard company_id-based product rules.
            # The custom Many2many field becomes the source of product visibility.
            vals["company_id"] = False
        return super().create(vals_list)

    def write(self, vals):
        if "company_ids" in vals:
            commands = vals["company_ids"]
            selected_ids = set()
            if commands and all(isinstance(command, (list, tuple)) for command in commands):
                for command in commands:
                    if command[0] == 6:
                        selected_ids = set(command[2])
                    elif command[0] == 4:
                        selected_ids.add(command[1])
                    elif command[0] == 3:
                        selected_ids.discard(command[1])
            if selected_ids and not selected_ids.issubset(set(self.env.companies.ids)):
                raise ValidationError(_("You can assign a product only to companies you are allowed to access."))
            vals = dict(vals)
            vals["company_id"] = False
        return super().write(vals)
