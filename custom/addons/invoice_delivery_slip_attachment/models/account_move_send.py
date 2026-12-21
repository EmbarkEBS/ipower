import logging
import re

from odoo import api, models

_logger = logging.getLogger(__name__)


class AccountMoveSend(models.AbstractModel):
    _inherit = "account.move.send"

    @api.model
    def _get_invoice_extra_attachments(self, move):
        """Include the standard invoice PDF and PDFs for related completed deliveries.

        Delivery slip PDFs are stored against the invoice so Odoo's standard
        invoice Send & Print flow can display and email them as attachments.
        """
        attachments = super()._get_invoice_extra_attachments(move)

        if move.move_type not in ("out_invoice", "out_receipt") or move.state != "posted":
            return attachments

        report = self.env.ref(
            "custom_delivery_slip_report.action_report_custom_delivery_slip",
            raise_if_not_found=False,
        )
        if not report:
            _logger.warning(
                "Delivery slip report action was not found. "
                "Expected XML ID: custom_delivery_slip_report.action_report_custom_delivery_slip"
            )
            return attachments

        if report.model != "stock.picking":
            _logger.warning(
                "Delivery slip report action must target stock.picking; found %s.",
                report.model,
            )
            return attachments

        # Invoice lines created from a Sales Order retain their sale_line_ids.
        sale_lines = move.invoice_line_ids.mapped("sale_line_ids")
        sale_orders = sale_lines.mapped("order_id")
        if not sale_orders:
            return attachments

        pickings = sale_orders.mapped("picking_ids").filtered(
            lambda picking: (
                picking.state == "done"
                and picking.picking_type_code == "outgoing"
                and picking.move_ids.filtered(
                    lambda stock_move: stock_move.sale_line_id in sale_lines
                )
            )
        )

        Attachment = self.env["ir.attachment"].sudo()
        for picking in pickings.sorted(lambda p: (p.date_done or p.scheduled_date, p.id)):
            marker = "invoice_delivery_slip_attachment:picking:%s" % picking.id
            existing = Attachment.search(
                [
                    ("res_model", "=", move._name),
                    ("res_id", "=", move.id),
                    ("description", "=", marker),
                    ("mimetype", "=", "application/pdf"),
                ],
                limit=1,
            )
            if existing:
                attachments |= existing
                continue

            try:
                pdf_content, output_type = self.env["ir.actions.report"].with_company(
                    move.company_id
                )._render_qweb_pdf(report.report_name, [picking.id])

                if output_type != "pdf" or not pdf_content:
                    _logger.warning(
                        "Delivery slip report returned no PDF for picking %s.",
                        picking.display_name,
                    )
                    continue

                safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", picking.name or str(picking.id))
                attachment = Attachment.create(
                    {
                        "name": "Delivery_Slip_%s.pdf" % safe_name,
                        "raw": pdf_content,
                        "mimetype": "application/pdf",
                        "res_model": move._name,
                        "res_id": move.id,
                        "company_id": move.company_id.id,
                        "description": marker,
                    }
                )
                attachments |= attachment
            except Exception:
                # Do not block sending the invoice if a custom delivery report
                # cannot be rendered. The issue is recorded in the server log.
                _logger.exception(
                    "Could not generate delivery slip PDF for picking %s "
                    "while preparing invoice %s.",
                    picking.display_name,
                    move.display_name,
                )

        return attachments
