from odoo import api, fields, models


class HistoricalBill(models.Model):
    _name = "historical.data.bill"
    _description = "Historical Vendor Bill"
    _order = "bill_date desc, id desc"

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )

    name = fields.Char(
        string="Reference",
        required=True,
        index=True,
        help="Vendor invoice number / bill reference.",
    )
    vendor_name = fields.Char(string="Vendor Name", required=True, index=True)
    bill_date = fields.Date(string="Bill Date", required=True)
    due_date = fields.Date(string="Due Date")
    payment_term = fields.Char(string="Payment Term")
    purchase_order_number = fields.Char(string="Purchase Order Number")
    currency = fields.Char(string="Currency")
    exchange_rate = fields.Float(string="Exchange Rate", digits=(16, 6), default=1.0)
    bill_status = fields.Selection(
        [
            ("draft", "Draft"),
            ("posted", "Posted"),
            ("paid", "Paid"),
            ("partial", "Partially Paid"),
            ("overdue", "Overdue"),
            ("cancelled", "Cancelled"),
        ],
        string="Bill Status",
        default="draft",
        required=True,
        tracking=False,
    )
    line_ids = fields.One2many(
        "historical.data.bill.line",
        "bill_id",
        string="Invoice Lines",
        copy=True,
    )
    subtotal = fields.Float(
        string="Subtotal",
        compute="_compute_totals",
        store=True,
        digits=(16, 2),
    )
    tax_total = fields.Float(
        string="Tax Total",
        compute="_compute_totals",
        store=True,
        digits=(16, 2),
    )
    total_amount = fields.Float(
        string="Total Amount",
        compute="_compute_totals",
        store=True,
        digits=(16, 2),
    )

    @api.depends("line_ids.item_amount", "line_ids.tax_amount")
    def _compute_totals(self):
        for bill in self:
            bill.subtotal = sum(bill.line_ids.mapped("item_amount"))
            bill.tax_total = sum(bill.line_ids.mapped("tax_amount"))
            bill.total_amount = bill.subtotal + bill.tax_total


class HistoricalBillLine(models.Model):
    _name = "historical.data.bill.line"
    _description = "Historical Vendor Bill Line"
    _order = "sequence, id"

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="bill_id.company_id",
        store=True,
        readonly=True,
        index=True,
    )

    sequence = fields.Integer(default=10)
    bill_id = fields.Many2one(
        "historical.data.bill",
        string="Bill",
        required=True,
        ondelete="cascade",
        index=True,
    )
    product_label = fields.Char(string="Product Label", required=True)
    account = fields.Char(string="Account")
    description = fields.Text(string="Description")
    quantity = fields.Float(string="Quantity", default=1.0, digits=(16, 4))
    price = fields.Float(string="Price", digits=(16, 2))
    tax_description = fields.Char(string="Tax Description")
    tax_amount = fields.Float(string="Tax Amount", digits=(16, 2))
    item_amount = fields.Float(
        string="Item Amount",
        compute="_compute_item_amount",
        store=True,
        digits=(16, 2),
    )

    @api.depends("quantity", "price")
    def _compute_item_amount(self):
        for line in self:
            line.item_amount = line.quantity * line.price
