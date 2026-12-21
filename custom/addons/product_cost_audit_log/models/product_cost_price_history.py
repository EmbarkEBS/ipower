from odoo import api, fields, models, _
from odoo.exceptions import AccessError


class ProductCostPriceHistory(models.Model):
    _name = "product.cost.price.history"
    _description = "Product Cost Price History"
    _order = "changed_on desc, id desc"
    _rec_name = "product_name"

    product_id = fields.Many2one(
        "product.product",
        string="Product Variant",
        ondelete="set null",
        index=True,
        readonly=True,
    )
    product_tmpl_id = fields.Many2one(
        "product.template",
        string="Product",
        ondelete="set null",
        index=True,
        readonly=True,
    )
    product_name = fields.Char(string="Product Name", required=True, readonly=True, index=True)
    default_code = fields.Char(string="Internal Reference", readonly=True, index=True)
    company_id = fields.Many2one(
        "res.company", string="Company", required=True, readonly=True, index=True
    )
    currency_id = fields.Many2one(
        "res.currency", string="Currency", required=True, readonly=True
    )
    old_cost = fields.Monetary(
        string="Previous Cost", currency_field="currency_id", required=True, readonly=True
    )
    new_cost = fields.Monetary(
        string="New Cost", currency_field="currency_id", required=True, readonly=True
    )
    difference = fields.Monetary(
        string="Difference",
        currency_field="currency_id",
        compute="_compute_difference",
        store=True,
        readonly=True,
    )
    change_type = fields.Selection(
        [("increase", "Increase"), ("decrease", "Decrease")],
        string="Change Type",
        compute="_compute_difference",
        store=True,
        readonly=True,
        index=True,
    )
    changed_by = fields.Many2one(
        "res.users", string="Changed By", required=True, readonly=True, index=True
    )
    changed_on = fields.Datetime(
        string="Changed On", required=True, readonly=True, default=fields.Datetime.now, index=True
    )

    @api.depends("old_cost", "new_cost")
    def _compute_difference(self):
        for record in self:
            record.difference = record.new_cost - record.old_cost
            record.change_type = "increase" if record.difference > 0 else "decrease"

    @api.model_create_multi
    def create(self, vals_list):
        # History rows are created by the tracking code with sudo(). Prevent
        # ordinary users from creating fabricated audit entries directly.
        if not self.env.su:
            raise AccessError(_("Cost price history entries are created automatically."))
        return super().create(vals_list)

    def write(self, vals):
        raise AccessError(_("Cost price history entries cannot be modified."))

    def unlink(self):
        raise AccessError(_("Cost price history entries cannot be deleted."))
