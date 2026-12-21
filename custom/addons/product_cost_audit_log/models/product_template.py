from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    cost_price_history_count = fields.Integer(
        string="Cost Price History Count",
        compute="_compute_cost_price_history_count",
    )

    def _compute_cost_price_history_count(self):
        History = self.env["product.cost.price.history"].sudo()
        grouped = History._read_group(
            [("product_tmpl_id", "in", self.ids)],
            ["product_tmpl_id"],
            ["__count"],
        )
        counts = {template.id: count for template, count in grouped}
        for template in self:
            template.cost_price_history_count = counts.get(template.id, 0)

    def action_view_cost_price_history(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Cost Price History",
            "res_model": "product.cost.price.history",
            "view_mode": "list,form",
            "domain": [("product_tmpl_id", "=", self.id)],
            "context": {"default_product_tmpl_id": self.id},
            "target": "current",
        }
