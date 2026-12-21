# Invoice Delivery Slip Attachments (Odoo 19)

Separate addon that adds PDFs from the existing custom Delivery Slip report to
the standard customer invoice **Send / Send & Print** email attachment list.

## Dependencies

- `account`
- `sale_stock`
- `custom_delivery_slip_report`

## Existing report identifiers expected

- Report action: `custom_delivery_slip_report.action_report_custom_delivery_slip`
- QWeb template: `custom_delivery_slip_report.delivery_slip_template`
- Report model: `stock.picking`

The addon calls the existing report action; it does not modify the report or its
template.

## Install

1. Copy `invoice_delivery_slip_attachment` into your Odoo.sh custom addons Git
   repository.
2. Push the change to your Odoo.sh branch.
3. Update the Apps list.
4. Install **Invoice Delivery Slip Attachments**.
5. Post a test customer invoice created from a Sales Order.
6. Click **Send** and check the attachment list before sending.

## Current selection behavior / important limitation

The addon finds completed outgoing pickings belonging to the Sales Order lines
linked to the invoice and attaches their Delivery Slip PDFs.

If the same Sales Order is invoiced in multiple separate invoices over time,
this initial version can attach the same completed delivery slips to each
invoice for that Sales Order. It does not yet allocate individual delivered
move quantities between successive invoices. Validate this behavior with your
partial-invoice workflow before production use.

The addon does not change invoice PDF generation, invoice email templates,
Sales Orders, stock moves, or the existing Delivery Slip report.
