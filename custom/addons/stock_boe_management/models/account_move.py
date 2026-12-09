from odoo import models, fields, api


class AccountMove(models.Model):
    _inherit = "account.move"

    boe_number = fields.Char(
        string="BOE Number",
        compute="_compute_boe_details",
        store=True,
        # readonly=True,
    )

    boe_date = fields.Date(
        string="BOE Date",
        compute="_compute_boe_details",
        store=True,
        # readonly=True,
    )

    @api.depends(
        "invoice_line_ids.purchase_line_id.order_id"
    )
    def _compute_boe_details(self):
        for move in self:
            move.boe_number = False
            move.boe_date = False

            if move.move_type != "in_invoice":
                continue

            purchase_orders = move.invoice_line_ids.mapped(
                "purchase_line_id.order_id"
            )

            if not purchase_orders:
                continue

            receipt = self.env["stock.picking"].search([
                ("purchase_id", "in", purchase_orders.ids),
                ("picking_type_id.code", "=", "incoming"),
            ], order="id desc", limit=1)

            if receipt:
                move.boe_number = receipt.boe_number
                move.boe_date = receipt.boe_date
# from odoo import models, fields, api


# class AccountMove(models.Model):
#     _inherit = "account.move"

#     boe_number = fields.Char(
#         string="BOE Number",
#         compute="_compute_boe_details",
#         store=True,
#         # readonly=True,
#     )

#     boe_date = fields.Date(
#         string="BOE Date",
#         compute="_compute_boe_details",
#         store=True,
#         # readonly=True,
#     )

#     @api.depends(
#         "invoice_line_ids.purchase_line_id.order_id"
#     )
#     def _compute_boe_details(self):
#         for move in self:
#             move.boe_number = False
#             move.boe_date = False

#             if move.move_type != "in_invoice":
#                 continue

#             purchase_orders = move.invoice_line_ids.mapped(
#                 "purchase_line_id.order_id"
#             )

#             if not purchase_orders:
#                 continue

#             receipt = self.env["stock.picking"].search([
#                 ("purchase_id", "in", purchase_orders.ids),
#                 ("picking_type_id.code", "=", "incoming"),
#             ], order="id desc", limit=1)

#             if receipt:
#                 move.boe_number = receipt.boe_number
#                 move.boe_date = receipt.boe_date
from odoo import models, fields, api


class AccountMove(models.Model):
    _inherit = "account.move"

    boe_number = fields.Char(
        string="BOE Number",
    )

    boe_date = fields.Date(
        string="BOE Date",
    )

    def _get_boe_details_from_receipt(self):
        self.ensure_one()

        purchase_orders = self.invoice_line_ids.mapped(
            "purchase_line_id.order_id"
        )

        if not purchase_orders:
            return {}

        receipt = self.env["stock.picking"].search([
            ("purchase_id", "in", purchase_orders.ids),
            ("picking_type_id.code", "=", "incoming"),
        ], order="id desc", limit=1)

        if receipt:
            return {
                "boe_number": receipt.boe_number,
                "boe_date": receipt.boe_date,
            }

        return {}

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)

        for move in moves:
            if move.move_type == "in_invoice":
                details = move._get_boe_details_from_receipt()

                if details:
                    update_vals = {}

                    if not move.boe_number:
                        update_vals["boe_number"] = details.get("boe_number")

                    if not move.boe_date:
                        update_vals["boe_date"] = details.get("boe_date")

                    if update_vals:
                        move.write(update_vals)

        return moves

    def write(self, vals):
        result = super().write(vals)

        if "invoice_line_ids" in vals:
            for move in self:
                if move.move_type != "in_invoice":
                    continue

                details = move._get_boe_details_from_receipt()

                if details:
                    update_vals = {}

                    if not move.boe_number:
                        update_vals["boe_number"] = details.get("boe_number")

                    if not move.boe_date:
                        update_vals["boe_date"] = details.get("boe_date")

                    if update_vals:
                        super(AccountMove, move).write(update_vals)

        return result