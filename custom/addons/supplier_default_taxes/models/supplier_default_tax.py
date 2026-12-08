from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class SupplierDefaultTax(models.Model):
    _name = "supplier.default.tax"
    _description = "Supplier Default Taxes"
    _rec_name = "partner_id"
    _order = "company_id, partner_id"
    _check_company_auto = True

    partner_id = fields.Many2one(
        "res.partner",
        string="Supplier",
        required=True,
        ondelete="cascade",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    sale_tax_ids = fields.Many2many(
        "account.tax",
        "supplier_default_tax_sale_rel",
        "default_tax_id",
        "tax_id",
        string="Default Sales Taxes",
        domain="[('type_tax_use', '=', 'sale'), '|', ('company_id', '=', False), ('company_id', '=', company_id)]",
        check_company=True,
    )
    purchase_tax_ids = fields.Many2many(
        "account.tax",
        "supplier_default_tax_purchase_rel",
        "default_tax_id",
        "tax_id",
        string="Default Purchase Taxes",
        domain="[('type_tax_use', '=', 'purchase'), '|', ('company_id', '=', False), ('company_id', '=', company_id)]",
        check_company=True,
    )

    _supplier_company_unique = models.Constraint(
        "UNIQUE(partner_id, company_id)",
        "Only one default tax configuration is allowed per supplier and company.",
    )

    @api.constrains("partner_id", "company_id")
    def _check_commercial_partner(self):
        for record in self:
            if record.partner_id != record.partner_id.commercial_partner_id:
                raise ValidationError(
                    _("Configure default taxes on the main commercial partner, not on a contact address.")
                )

    @api.constrains("sale_tax_ids", "purchase_tax_ids", "company_id")
    def _check_tax_company_and_type(self):
        for record in self:
            invalid_sale = record.sale_tax_ids.filtered(
                lambda tax: tax.type_tax_use != "sale"
                or tax.company_id not in (False, record.company_id)
            )
            invalid_purchase = record.purchase_tax_ids.filtered(
                lambda tax: tax.type_tax_use != "purchase"
                or tax.company_id not in (False, record.company_id)
            )
            if invalid_sale:
                raise ValidationError(
                    _("Sales Taxes must be Sales taxes belonging to the selected company.")
                )
            if invalid_purchase:
                raise ValidationError(
                    _("Purchase Taxes must be Purchase taxes belonging to the selected company.")
                )
