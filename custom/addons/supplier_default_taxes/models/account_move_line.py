from odoo import models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    def _get_computed_taxes(self):
        self.ensure_one()
        move = self.move_id
        if move.is_sale_document(include_receipts=True):
            tax_field = "sale_tax_ids"
            tax_use = "sale"
        elif move.is_purchase_document(include_receipts=True):
            tax_field = "purchase_tax_ids"
            tax_use = "purchase"
        else:
            return super()._get_computed_taxes()

        config = move.partner_id._get_supplier_default_tax_config(move.company_id)
        configured_taxes = config[tax_field] if config else self.env["account.tax"]
        configured_taxes = configured_taxes.filtered(
            lambda tax: tax.type_tax_use == tax_use
            and tax.company_id in (False, move.company_id)
        )
        if not configured_taxes:
            return super()._get_computed_taxes()

        taxes = configured_taxes._filter_taxes_by_company(move.company_id)
        if move.fiscal_position_id:
            taxes = move.fiscal_position_id.map_tax(taxes)
        return taxes.with_env(self.env)
