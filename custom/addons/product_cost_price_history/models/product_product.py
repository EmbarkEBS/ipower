from markupsafe import Markup, escape

from odoo import fields, models
from odoo.tools.float_utils import float_compare


class ProductProduct(models.Model):
    _inherit = "product.product"

    def write(self, vals):
        """Track effective standard_price changes and post them to product chatter.

        Tracking at product.product.write covers product template cost edits,
        variant edits, imports, and ORM writes from other modules.
        """
        if "standard_price" not in vals or self.env.context.get(
            "skip_product_cost_price_history"
        ):
            return super().write(vals)

        company = self.env.company
        currency = company.currency_id
        changed_by = self.env.user

        before = {
            product.id: product.with_company(company).standard_price
            for product in self
        }

        result = super().write(vals)

        History = self.env["product.cost.price.history"].sudo()
        for product in self:
            old_cost = before.get(product.id, 0.0)
            new_cost = product.with_company(company).standard_price

            if float_compare(
                old_cost,
                new_cost,
                precision_rounding=currency.rounding,
            ) == 0:
                continue

            difference = new_cost - old_cost
            change_label = "Increased" if difference > 0 else "Decreased"
            changed_on = fields.Datetime.now()

            history = History.create(
                {
                    "product_id": product.id,
                    "product_tmpl_id": product.product_tmpl_id.id,
                    "product_name": product.display_name,
                    "default_code": product.default_code or False,
                    "company_id": company.id,
                    "currency_id": currency.id,
                    "old_cost": old_cost,
                    "new_cost": new_cost,
                    "changed_by": changed_by.id,
                    "changed_on": changed_on,
                }
            )

            # Keep the chatter entry compact, similar to Odoo field tracking.
            # Chatter metadata already displays the author and timestamp.
            # Include the company because product cost is company-dependent.
            amount_old = f"{old_cost:,.2f}"
            amount_new = f"{new_cost:,.2f}"
            body = Markup(
                "<p><strong>Cost Price:</strong> "
                "{old_cost} &#8594; {new_cost} "
                "<span class=\"text-muted\">({company})</span></p>"
            ).format(
                old_cost=escape(amount_old),
                new_cost=escape(amount_new),
                company=escape(company.display_name),
            )

            # Post on the product template so the entry is visible in the
            # product form chatter, including changes made on a variant.
            product.product_tmpl_id.message_post(
                body=body,
                message_type="comment",
                subtype_xmlid="mail.mt_note",
                author_id=changed_by.partner_id.id,
            )

        return result
