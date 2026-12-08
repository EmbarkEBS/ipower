from odoo import api, models


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    def _compute_tax_id(self):
        for line in self:
            if not line.product_id:
                continue
            config = line.order_id.partner_id._get_supplier_default_tax_config(line.company_id)
            if config and config.purchase_tax_ids:
                taxes = config.purchase_tax_ids._filter_taxes_by_company(line.company_id)
                fiscal_position = line.order_id.fiscal_position_id
                line.tax_ids = fiscal_position.map_tax(taxes) if fiscal_position else taxes
            else:
                super(PurchaseOrderLine, line)._compute_tax_id()

    def _apply_supplier_default_tax(self):
        lines = self.filtered(lambda line: line.product_id and not line.display_type)
        lines._compute_tax_id()


    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._apply_supplier_default_tax()
        return lines

    def write(self, vals):
        result = super().write(vals)
        if {"product_id", "order_id"} & set(vals):
            self._apply_supplier_default_tax()
        return result
