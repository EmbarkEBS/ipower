from odoo import api, models


class AccountMove(models.Model):
    _inherit = "account.move"

    @api.onchange("partner_id", "company_id", "fiscal_position_id")
    def _onchange_supplier_default_taxes(self):
        for move in self:
            if move.state != "draft":
                continue
            invoice_lines = move.invoice_line_ids.filtered(
                lambda line: line.product_id and line.display_type not in (
                    "line_section", "line_subsection", "line_note"
                )
            )
            if invoice_lines:
                invoice_lines._compute_tax_ids()

    def write(self, vals):
        result = super().write(vals)
        if {"partner_id", "company_id", "fiscal_position_id"} & set(vals):
            for move in self.filtered(lambda rec: rec.state == "draft"):
                move.invoice_line_ids.filtered(
                    lambda line: line.product_id and line.display_type not in (
                        "line_section", "line_subsection", "line_note"
                    )
                )._compute_tax_ids()
        return result
