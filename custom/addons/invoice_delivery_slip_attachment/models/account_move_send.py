
import logging
import re

from odoo import api, models
from odoo.tools.float_utils import float_is_zero

_logger = logging.getLogger(__name__)


class AccountMoveSend(models.AbstractModel):
    _inherit = "account.move.send"

    @api.model
    def _get_fifo_delivery_pickings_for_invoice(self, invoice):
        """
        Identify Delivery Orders allocated to this invoice using FIFO.

        Allocation is performed separately for each Sales Order line.
        Completed deliveries are consumed oldest first.
        """

        current_invoice_pickings = self.env["stock.picking"]

        sale_lines = invoice.invoice_line_ids.filtered(
            lambda line: line.display_type == "product"
        ).mapped("sale_line_ids")

        for sale_line in sale_lines:

            # Find completed outgoing stock moves for this Sales Order line.
            delivery_moves = sale_line.order_id.picking_ids.filtered(
                lambda picking: (
                    picking.state == "done"
                    and picking.picking_type_code == "outgoing"
                )
            ).mapped("move_ids").filtered(
                lambda stock_move: (
                    stock_move.sale_line_id == sale_line
                    and stock_move.state == "done"
                    and stock_move.quantity > 0
                )
            )

            # FIFO: oldest completed delivery first.
            delivery_moves = delivery_moves.sorted(
                key=lambda stock_move: (
                    stock_move.picking_id.date_done
                    or stock_move.picking_id.scheduled_date,
                    stock_move.picking_id.id,
                    stock_move.id,
                )
            )

            # Convert delivered quantities into Sales Order line UoM.
            remaining_by_move = {}

            for stock_move in delivery_moves:
                remaining_by_move[stock_move.id] = (
                    stock_move.product_uom._compute_quantity(
                        stock_move.quantity,
                        sale_line.product_uom_id,
                        round=False,
                    )
                )

            # Find all posted customer invoices for this Sales Order line.
            invoice_lines = sale_line._get_invoice_lines().filtered(
                lambda line: (
                    line.move_id.state == "posted"
                    and line.move_id.move_type == "out_invoice"
                    and line.display_type == "product"
                    and line.quantity > 0
                )
            )

            # Allocate invoices chronologically.
            invoice_lines = invoice_lines.sorted(
                key=lambda line: (
                    line.move_id.invoice_date or line.move_id.date,
                    line.move_id.id,
                    line.id,
                )
            )

            for invoice_line in invoice_lines:

                invoice_qty = (
                    invoice_line.product_uom_id._compute_quantity(
                        invoice_line.quantity,
                        sale_line.product_uom_id,
                        round=False,
                    )
                )

                qty_to_allocate = invoice_qty

                for stock_move in delivery_moves:

                    remaining_qty = remaining_by_move.get(
                        stock_move.id, 0.0
                    )

                    if float_is_zero(
                        remaining_qty,
                        precision_rounding=sale_line.product_uom_id.rounding,
                    ):
                        continue

                    allocated_qty = min(
                        qty_to_allocate,
                        remaining_qty,
                    )

                    remaining_by_move[stock_move.id] -= allocated_qty
                    qty_to_allocate -= allocated_qty

                    # Add picking only when this invoice receives
                    # a quantity allocation from this delivery.
                    if (
                        invoice_line.move_id == invoice
                        and allocated_qty > 0
                    ):
                        current_invoice_pickings |= stock_move.picking_id

                    if float_is_zero(
                        qty_to_allocate,
                        precision_rounding=sale_line.product_uom_id.rounding,
                    ):
                        break

        return current_invoice_pickings

    @api.model
    def _get_invoice_extra_attachments(self, move):

        attachments = super()._get_invoice_extra_attachments(move)

        if move.move_type != "out_invoice" or move.state != "posted":
            return attachments

        # Existing custom Delivery Slip report.
        report = self.env.ref(
            "custom_delivery_slip_report.action_report_custom_delivery_slip",
            raise_if_not_found=False,
        )

        if not report:
            _logger.warning(
                "Delivery Slip report action not found."
            )
            return attachments

        if report.model != "stock.picking":
            _logger.warning(
                "Delivery Slip report must target stock.picking."
            )
            return attachments

        # Get only FIFO-matched Delivery Orders.
        pickings = self._get_fifo_delivery_pickings_for_invoice(move)

        Attachment = self.env["ir.attachment"].sudo()

        marker_prefix = (
            "invoice_delivery_slip_attachment:picking:"
        )

        # Find previously generated Delivery Slip attachments.
        generated_attachments = Attachment.search([
            ("res_model", "=", move._name),
            ("res_id", "=", move.id),
            ("description", "like", marker_prefix + "%"),
            ("mimetype", "=", "application/pdf"),
        ])

        wanted_markers = {
            marker_prefix + str(picking.id)
            for picking in pickings
        }

        # Remove attachments no longer required by FIFO.
        stale_attachments = generated_attachments.filtered(
            lambda attachment:
                attachment.description not in wanted_markers
        )

        if stale_attachments:
            stale_attachments.unlink()

        # Generate PDF for each relevant Delivery Order.
        for picking in pickings.sorted(
            key=lambda p: (
                p.date_done or p.scheduled_date,
                p.id,
            )
        ):

            marker = marker_prefix + str(picking.id)

            existing = generated_attachments.filtered(
                lambda attachment:
                    attachment.description == marker
            )[:1]

            if existing:
                attachments |= existing
                continue

            try:
                pdf_content, output_type = (
                    self.env["ir.actions.report"]
                    .with_company(move.company_id)
                    ._render_qweb_pdf(
                        report.report_name,
                        [picking.id],
                    )
                )

                if output_type != "pdf" or not pdf_content:
                    _logger.warning(
                        "No PDF generated for %s",
                        picking.display_name,
                    )
                    continue

                safe_name = re.sub(
                    r"[^A-Za-z0-9_.-]+",
                    "_",
                    picking.name or str(picking.id),
                )

                attachment = Attachment.create({
                    "name": "Delivery_Slip_%s.pdf" % safe_name,
                    "raw": pdf_content,
                    "mimetype": "application/pdf",
                    "res_model": move._name,
                    "res_id": move.id,
                    "company_id": move.company_id.id,
                    "description": marker,
                })

                attachments |= attachment

            except Exception:
                _logger.exception(
                    "Could not generate Delivery Slip for %s "
                    "while preparing invoice %s",
                    picking.display_name,
                    move.display_name,
                )

        return attachments
