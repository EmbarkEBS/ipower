from odoo import api, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    @api.depends(
        "product_id",
        "company_id",
        "order_partner_id",
        "order_id.fiscal_position_id",
    )
    def _compute_tax_ids(self):
        super()._compute_tax_ids()
        for line in self:
            if not line.product_id or line.product_type == "combo" or not line.company_id:
                continue
            config = line.order_id.partner_id._get_supplier_default_tax_config(line.company_id)
            if config and config.sale_tax_ids:
                taxes = config.sale_tax_ids._filter_taxes_by_company(line.company_id)
                fiscal_position = line.order_id.fiscal_position_id
                line.tax_ids = fiscal_position.map_tax(taxes) if fiscal_position else taxes
