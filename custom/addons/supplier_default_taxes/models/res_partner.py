from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    supplier_default_tax_ids = fields.One2many(
        "supplier.default.tax",
        "partner_id",
        string="Company Default Taxes",
        help="Sales and purchase tax defaults configured separately for each company.",
    )

    def _get_supplier_default_tax_config(self, company):
        self.ensure_one()
        commercial_partner = self.commercial_partner_id
        if not commercial_partner or not company:
            return self.env["supplier.default.tax"]
        return self.env["supplier.default.tax"].with_company(company).search(
            [
                ("partner_id", "=", commercial_partner.id),
                ("company_id", "=", company.id),
            ],
            limit=1,
        )
