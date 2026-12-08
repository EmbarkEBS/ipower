from odoo import api, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.onchange("partner_id", "company_id", "fiscal_position_id")
    def _onchange_supplier_default_taxes(self):
        for order in self:
            order.order_line.filtered(
                lambda line: line.product_id and not line.display_type
            )._apply_supplier_default_tax()

    def write(self, vals):
        result = super().write(vals)
        if {"partner_id", "company_id", "fiscal_position_id"} & set(vals):
            for order in self:
                order.order_line.filtered(
                    lambda line: line.product_id and not line.display_type
                )._apply_supplier_default_tax()
        return result
