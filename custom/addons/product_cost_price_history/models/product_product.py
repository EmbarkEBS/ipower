from odoo import models
from odoo.tools.float_utils import float_compare


class ProductProduct(models.Model):
    _inherit = "product.product"

    def write(self, vals):
        """Track effective standard_price changes in the active company.

        In Odoo, product.template.standard_price is an inverse/computed field
        whose setter writes the variant's standard_price. Tracking at
        product.product.write therefore covers template edits, variant edits,
        imports, and ORM writes from other modules without double logging.
        """
        if "standard_price" not in vals or self.env.context.get(
            "skip_product_cost_price_history"
        ):
            return super().write(vals)

        company = self.env.company
        currency = company.currency_id

        # standard_price is company-dependent. Always read it in the company
        # whose value is being written, rather than relying on an arbitrary
        # product/company context.
        before = {
            product.id: product.with_company(company).standard_price
            for product in self
        }

        result = super().write(vals)

        History = self.env["product.cost.price.history"].sudo()
        history_values = []
        for product in self:
            old_cost = before.get(product.id, 0.0)
            new_cost = product.with_company(company).standard_price
            if float_compare(
                old_cost,
                new_cost,
                precision_rounding=currency.rounding,
            ) == 0:
                continue

            history_values.append(
                {
                    "product_id": product.id,
                    "product_tmpl_id": product.product_tmpl_id.id,
                    "product_name": product.display_name,
                    "default_code": product.default_code or False,
                    "company_id": company.id,
                    "currency_id": currency.id,
                    "old_cost": old_cost,
                    "new_cost": new_cost,
                    "changed_by": self.env.user.id,
                }
            )

        if history_values:
            History.create(history_values)
        return result
