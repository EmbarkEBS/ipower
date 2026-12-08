from odoo import api, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    @api.onchange("partner_id", "company_id", "fiscal_position_id")
    def _onchange_supplier_default_taxes(self):
        for order in self:
            order.order_line.filtered(
                lambda line: line.product_id and not line.display_type
            )._compute_tax_ids()
