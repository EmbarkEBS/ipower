from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from markupsafe import Markup, escape

class BillOfEntry(models.Model):
    _name = "bill.of.entry"
    _description = "Bill of Entry"
    _order = "id desc"

    name = fields.Char(
        string="Reference",
        required=True,
        copy=False,
        default="New",
    )

    additional_bill_ids = fields.One2many(
        "bill.of.entry.additional.bill",
        "bill_of_entry_id",
        string="Additional Vendor Bills",
    )
    
    additional_account_line_ids = fields.One2many(
        "bill.of.entry.additional.account.line",
        "bill_of_entry_id",
        string="Account Allocation Details",
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
    )

    currency_id = fields.Many2one(
        "res.currency",
        related="company_id.currency_id",
        store=True,
        readonly=True,
    )

    purchase_order_id = fields.Many2one(
        "purchase.order",
        string="Purchase Order",
        required=True,
        check_company=True,
        domain="[('company_id', '=', company_id)]",
    )

    boe_number = fields.Char(
        string="BOE Number",
        compute="_compute_boe_details",
        readonly=True,
    )

    boe_date = fields.Date(
        string="BOE Date",
        compute="_compute_boe_details",
        readonly=True,
    )

    vendor_bill_ids = fields.Many2many(
        "account.move",
        string="Vendor Bills",
        compute="_compute_vendor_bill_ids",
        readonly=True,
    )

    vendor_bill_line_ids = fields.One2many(
        "bill.of.entry.vendor.bill.line",
        "bill_of_entry_id",
        string="Vendor Bills",
    )

    additional_bill_line_ids = fields.One2many(
        "bill.of.entry.additional.line",
        "bill_of_entry_id",
        string="Additional Bill Invoice Lines",
    )

    additional_bill_summary_ids = fields.One2many(
        "bill.of.entry.additional.summary",
        "bill_of_entry_id",
        string="Account Summary",
        readonly=True,
    )

    additional_account_summary_html = fields.Html(
        string="Account Allocation Summary",
        compute="_compute_additional_account_summary_html",
        readonly=True,
    )

    # @api.depends(
    #     "vendor_bill_line_ids.account_id",
    #     "vendor_bill_line_ids.total_aed",
    #     "additional_account_line_ids.account_id",
    #     "additional_account_line_ids.currency_id",
    #     "additional_account_line_ids.allocated_amount",
    # )
    # def _compute_additional_account_summary_html(self):
    #     for record in self:
    #         totals = {}

    #         for line in record.vendor_bill_line_ids:
    #             if not line.account_id:
    #                 continue

    #             account_id = line.account_id.id

    #             if account_id not in totals:
    #                 totals[account_id] = {
    #                     "account": line.account_id.display_name,
    #                     "amount": 0.0,
    #                 }

    #             totals[account_id]["amount"] += line.total_aed

    #         rows = []
    #         grand_total = 0.0

    #         for item in sorted(
    #             totals.values(),
    #             key=lambda value: value["account"],
    #         ):
    #             amount = record.currency_id.round(item["amount"])
    #             grand_total += amount

    #             formatted_amount = f"{amount:,.2f}"
    #             currency = record.currency_id

    #             if currency.position == "before":
    #                 formatted_amount = (
    #                     f"{currency.symbol} {formatted_amount}"
    #                 )
    #             else:
    #                 formatted_amount = (
    #                     f"{formatted_amount} {currency.symbol}"
    #                 )

    #             rows.append(
    #                 Markup(
    #                     "<tr><td>{}</td>"
    #                     "<td class='text-end'>{}</td></tr>"
    #                 ).format(
    #                     escape(item["account"]),
    #                     escape(formatted_amount),
    #                 )
    #             )

    #         if rows:
    #             grand_total = record.currency_id.round(grand_total)

    #             total_formatted = f"{grand_total:,.2f}"

    #             if record.currency_id.position == "before":
    #                 total_formatted = (
    #                     f"{record.currency_id.symbol} {total_formatted}"
    #                 )
    #             else:
    #                 total_formatted = (
    #                     f"{total_formatted} {record.currency_id.symbol}"
    #                 )

    #             record.additional_account_summary_html = Markup(
    #                 """
    #                 <table class="table table-sm table-bordered">
    #                     <thead>
    #                         <tr>
    #                             <th>Account</th>
    #                             <th class="text-end">
    #                                 Account-wise Allocated Amount
    #                             </th>
    #                         </tr>
    #                     </thead>
    #                     <tbody>{}</tbody>
    #                     <tfoot>
    #                         <tr>
    #                             <th>Total</th>
    #                             <th class="text-end">{}</th>
    #                         </tr>
    #                     </tfoot>
    #                 </table>
    #                 """
    #             ).format(
    #                 Markup("").join(rows),
    #                 escape(total_formatted),
    #             )
    #         else:
    #             record.additional_account_summary_html = Markup(
    #                 "<p>No account allocations available.</p>"
    #             )
    @api.depends(
        "vendor_bill_line_ids.account_id",
        "vendor_bill_line_ids.total_aed",
        "additional_account_line_ids.account_id",
        "additional_account_line_ids.currency_id",
        "additional_account_line_ids.allocated_amount",
    )
    def _compute_additional_account_summary_html(self):
        for record in self:
            totals = {}
    
            # --------------------------------------------------
            # 1. Vendor Bill totals (converted to company currency)
            # --------------------------------------------------
            for line in record.vendor_bill_line_ids:
                if not line.account_id or not record.currency_id:
                    continue
    
                account_id = line.account_id.id
                currency_id = record.currency_id.id
                key = (account_id, currency_id)
    
                if key not in totals:
                    totals[key] = {
                        "account": line.account_id.display_name,
                        "currency": record.currency_id,
                        "amount": 0.0,
                    }
    
                totals[key]["amount"] += line.total_aed or 0.0
    
            # --------------------------------------------------
            # 2. Additional Bill allocation totals
            # --------------------------------------------------
            for line in record.additional_account_line_ids:
                if not line.account_id or not line.currency_id:
                    continue
    
                account_id = line.account_id.id
                currency_id = line.currency_id.id
                key = (account_id, currency_id)
    
                if key not in totals:
                    totals[key] = {
                        "account": line.account_id.display_name,
                        "currency": line.currency_id,
                        "amount": 0.0,
                    }
    
                totals[key]["amount"] += line.allocated_amount or 0.0
    
            # --------------------------------------------------
            # 3. Prepare summary rows and currency-wise totals
            # --------------------------------------------------
            rows = []
            currency_totals = {}
    
            sorted_items = sorted(
                totals.values(),
                key=lambda item: (
                    item["currency"].name,
                    item["account"],
                ),
            )
    
            for item in sorted_items:
                currency = item["currency"]
                amount = currency.round(item["amount"])
    
                currency_id = currency.id
    
                currency_totals[currency_id] = (
                    currency_totals.get(currency_id, 0.0) + amount
                )
    
                formatted_amount = f"{amount:,.2f}"
    
                if currency.position == "before":
                    formatted_amount = (
                        f"{currency.symbol} {formatted_amount}"
                    )
                else:
                    formatted_amount = (
                        f"{formatted_amount} {currency.symbol}"
                    )
    
                rows.append(
                    Markup(
                        """
                        <tr>
                            <td>{}</td>
                            <td>{}</td>
                            <td class="text-end">{}</td>
                        </tr>
                        """
                    ).format(
                        escape(item["account"]),
                        escape(currency.name),
                        escape(formatted_amount),
                    )
                )
    
            # --------------------------------------------------
            # 4. Prepare currency-wise grand totals
            # --------------------------------------------------
            footer_rows = []
    
            for currency_id, total in currency_totals.items():
                currency = self.env["res.currency"].browse(currency_id)
                total = currency.round(total)
    
                formatted_total = f"{total:,.2f}"
    
                if currency.position == "before":
                    formatted_total = (
                        f"{currency.symbol} {formatted_total}"
                    )
                else:
                    formatted_total = (
                        f"{formatted_total} {currency.symbol}"
                    )
    
                footer_rows.append(
                    Markup(
                        """
                        <tr>
                            <th colspan="2">Total ({})</th>
                            <th class="text-end">{}</th>
                        </tr>
                        """
                    ).format(
                        escape(currency.name),
                        escape(formatted_total),
                    )
                )
    
            # --------------------------------------------------
            # 5. Display summary
            # --------------------------------------------------
            if rows:
                record.additional_account_summary_html = Markup(
                    """
                    <table class="table table-sm table-bordered">
                        <thead>
                            <tr>
                                <th>Account</th>
                                <th>Currency</th>
                                <th class="text-end">
                                    Account-wise Allocated Amount
                                </th>
                            </tr>
                        </thead>
                        <tbody>{}</tbody>
                        <tfoot>{}</tfoot>
                    </table>
                    """
                ).format(
                    Markup("").join(rows),
                    Markup("").join(footer_rows),
                )
            else:
                record.additional_account_summary_html = Markup(
                    "<p>No account allocations available.</p>"
                )
    
    # @api.depends(
    #     "additional_bill_line_ids.account_id",
    #     "additional_bill_line_ids.currency_id",
    #     "additional_bill_line_ids.allocated_amount",
    # )
    # def _compute_additional_account_summary_html(self):
    #     for record in self:
    #         totals = {}
    
    #         for line in record.additional_bill_line_ids:
    #             if not line.account_id or not line.currency_id:
    #                 continue
    
    #             key = (line.account_id.id, line.currency_id.id)
    
    #             if key not in totals:
    #                 totals[key] = {
    #                     "account": line.account_id.display_name,
    #                     "currency": line.currency_id,
    #                     "amount": 0.0,
    #                 }
    
    #             totals[key]["amount"] += line.allocated_amount
    
    #         rows = []
    
    #         for item in sorted(
    #             totals.values(),
    #             key=lambda value: value["account"],
    #         ):
    #             currency = item["currency"]
    #             amount = currency.round(item["amount"])
    #             formatted_amount = f"{amount:,.2f}"
    
    #             if currency.position == "before":
    #                 formatted_amount = f"{currency.symbol} {formatted_amount}"
    #             else:
    #                 formatted_amount = f"{formatted_amount} {currency.symbol}"
    
    #             rows.append(
    #                 Markup(
    #                     "<tr><td>{}</td><td class='text-end'>{}</td></tr>"
    #                 ).format(
    #                     escape(item["account"]),
    #                     escape(formatted_amount),
    #                 )
    #             )
    
    #         if rows:
    #             record.additional_account_summary_html = Markup(
    #                 """
    #                 <table class="table table-sm table-bordered">
    #                     <thead>
    #                         <tr>
    #                             <th>Account</th>
    #                             <th class="text-end">Total Allocated Amount</th>
    #                         </tr>
    #                     </thead>
    #                     <tbody>{}</tbody>
    #                 </table>
    #                 """
    #             ).format(Markup("").join(rows))
    #         else:
    #             record.additional_account_summary_html = Markup(
    #                 "<p>No account allocations available.</p>"
    #             )
    notes = fields.Text(string="Notes")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("bill.of.entry")
                    or "New"
                )
    
        records = super().create(vals_list)
        records._sync_vendor_bill_lines()
        return records
    
    
    def write(self, vals):
        result = super().write(vals)
    
        if "purchase_order_id" in vals or "company_id" in vals:
            self._sync_vendor_bill_lines()
    
        return result
    
    
    def _get_vendor_bills(self):
        self.ensure_one()
    
        if not self.purchase_order_id:
            return self.env["account.move"]
    
        return self.env["account.move"].search([
            ("move_type", "=", "in_invoice"),
            ("state", "=", "posted"),
            ("company_id", "=", self.company_id.id),
            (
                "invoice_line_ids.purchase_line_id.order_id",
                "=",
                self.purchase_order_id.id,
            ),
        ])
    
    
    def _get_vendor_bill_currency_rate(self, bill):
        self.ensure_one()
    
        company_currency = self.company_id.currency_id
        bill_currency = bill.currency_id
    
        if company_currency == bill_currency:
            return 1.0
    
        rate_date = bill.invoice_date or bill.date or fields.Date.context_today(self)
    
        # Conversion direction: AED to USD.
        # Example: 1 AED = 0.272109 USD.
        return self.env["res.currency"]._get_conversion_rate(
            company_currency,
            bill_currency,
            self.company_id,
            rate_date,
        )
    
    
    def _sync_vendor_bill_lines(self):
        Line = self.env["bill.of.entry.vendor.bill.line"]
    
        for record in self:
            bills = record._get_vendor_bills()
    
            existing_lines = Line.search([
                ("bill_of_entry_id", "=", record.id),
            ])
    
            existing_by_bill = {
                line.move_id.id: line
                for line in existing_lines
                if line.move_id
            }
    
            bill_ids = bills.ids
    
            # Remove records for bills no longer linked to this PO.
            obsolete_lines = existing_lines.filtered(
                lambda line: (
                    not line.move_id
                    or line.move_id.id not in bill_ids
                )
            )
            obsolete_lines.unlink()
    
            # Create missing vendor bill records.
            for bill in bills:
                if bill.id not in existing_by_bill:
                    Line.create({
                        "bill_of_entry_id": record.id,
                        "move_id": bill.id,
                        "currency_rate": (
                            record._get_vendor_bill_currency_rate(bill)
                        ),
                    })
    
    
    # @api.onchange("purchase_order_id", "company_id")
    # def _onchange_vendor_bill_lines(self):
    #     for record in self:
    #         bills = record._get_vendor_bills()
    
    #         existing_rates = {
    #             line.move_id.id: line.currency_rate
    #             for line in record.vendor_bill_line_ids
    #             if line.move_id
    #         }
    
    #         commands = [(5, 0, 0)]
    
    #         for bill in bills:
    #             rate = existing_rates.get(bill.id)
    
    #             if rate is None:
    #                 rate = record._get_vendor_bill_currency_rate(bill)
    
    #             commands.append((0, 0, {
    #                 "move_id": bill.id,
    #                 "currency_rate": rate,
    #             }))
    
    #         record.vendor_bill_line_ids = commands

    @api.depends("purchase_order_id")
    def _compute_boe_details(self):
        Picking = self.env["stock.picking"]

        for record in self:
            record.boe_number = False
            record.boe_date = False

            if not record.purchase_order_id:
                continue

            receipts = Picking.search(
                [
                    ("purchase_id", "=", record.purchase_order_id.id),
                    ("picking_type_id.code", "=", "incoming"),
                    "|",
                    ("boe_number", "!=", False),
                    ("boe_date", "!=", False),
                ],
                order="date_done desc, scheduled_date desc, id desc",
                limit=1,
            )

            if receipts:
                record.boe_number = receipts.boe_number
                record.boe_date = receipts.boe_date

    @api.depends("purchase_order_id")
    def _compute_vendor_bill_ids(self):
        Move = self.env["account.move"]

        for record in self:
            if not record.purchase_order_id:
                record.vendor_bill_ids = Move
                continue

            bills = Move.search(
                [
                    ("move_type", "=", "in_invoice"),
                    ("state", "=", "posted"),
                    ("company_id", "=", record.company_id.id),
                    (
                        "invoice_line_ids.purchase_line_id.order_id",
                        "=",
                        record.purchase_order_id.id,
                    ),
                ]
            )

            record.vendor_bill_ids = bills

    account_wise_allocated_summary = fields.Char(
        string="Account-wise Allocated Amount",
        compute="_compute_account_wise_allocated_summary",
    )
    
    @api.depends(
        "additional_bill_line_ids.account_id",
        "additional_bill_line_ids.currency_id",
        "additional_bill_line_ids.allocated_amount",
    )
    def _compute_account_wise_allocated_summary(self):
        for record in self:
            totals = {}
    
            for line in record.additional_bill_line_ids:
                if not line.account_id or not line.currency_id:
                    continue
    
                key = (line.account_id.id, line.currency_id.id)
    
                if key not in totals:
                    totals[key] = {
                        "account": line.account_id.display_name,
                        "currency": line.currency_id,
                        "amount": 0.0,
                    }
    
                totals[key]["amount"] += line.allocated_amount
    
            summary = []
    
            for item in totals.values():
                currency = item["currency"]
                amount = currency.round(item["amount"])
    
                formatted_amount = f"{amount:,.2f}"
    
                if currency.position == "before":
                    formatted_amount = f"{currency.symbol} {formatted_amount}"
                else:
                    formatted_amount = f"{formatted_amount} {currency.symbol}"
    
                summary.append(
                    f"{item['account']}: {formatted_amount}"
                )
    
            record.account_wise_allocated_summary = " | ".join(summary)

    # @api.onchange("additional_bill_ids")
    # def _onchange_additional_bill_ids(self):
    #     for record in self:
    #         commands = [fields.Command.clear()]
    
    #         for additional_bill in record.additional_bill_ids:
    #             bill = additional_bill.move_id
    
    #             if not bill:
    #                 continue
    
    #             account_ids = bill.invoice_line_ids.filtered(
    #                 lambda line: (
    #                     line.display_type == "product"
    #                     and line.account_id
    #                 )
    #             ).mapped("account_id")
    
    #             for account in account_ids:
    #                 # Avoid duplicate account rows for the same bill.
    #                 existing = record.additional_account_line_ids.filtered(
    #                     lambda line: (
    #                         line.move_id == bill
    #                         and line.account_id == account
    #                     )
    #                 )
    
    #                 percentage = (
    #                     existing[:1].percentage if existing else 100.0
    #                 )
    
    #                 commands.append(
    #                     fields.Command.create({
    #                         "additional_bill_id": additional_bill.id,
    #                         "move_id": bill.id,
    #                         "account_id": account.id,
    #                         "percentage": percentage,
    #                     })
    #                 )
    
    #         record.additional_account_line_ids = commands


class BillOfEntryAdditionalLine(models.Model):
    _name = "bill.of.entry.additional.line"
    _description = "Bill of Entry Additional Invoice Line"

    bill_of_entry_id = fields.Many2one(
        "bill.of.entry",
        string="Bill of Entry",
        required=True,
        ondelete="cascade",
    )

    company_id = fields.Many2one(
        related="bill_of_entry_id.company_id",
        store=True,
        readonly=True,
    )

    invoice_line_id = fields.Many2one(
        "account.move.line",
        string="Vendor Bill Invoice Line",
        required=True,
        check_company=True,
        domain=[
            ("move_id.move_type", "=", "in_invoice"),
            ("move_id.state", "=", "posted"),
            ("display_type", "=", "product"),
        ],
    )

    move_id = fields.Many2one(
        "account.move",
        string="Vendor Bill",
        related="invoice_line_id.move_id",
        readonly=True,
    )

    vendor_id = fields.Many2one(
        "res.partner",
        string="Supplier",
        related="move_id.partner_id",
        readonly=True,
    )

    invoice_date = fields.Date(
        string="Invoice Date",
        related="move_id.invoice_date",
        readonly=True,
    )

    invoice_line_name = fields.Char(
        string="Invoice Line",
        related="invoice_line_id.name",
        readonly=True,
    )

    quantity = fields.Float(
        string="Quantity",
        related="invoice_line_id.quantity",
        readonly=True,
    )

    price_unit = fields.Float(
        string="Unit Price",
        related="invoice_line_id.price_unit",
        readonly=True,
    )

    subtotal = fields.Monetary(
        string="Subtotal",
        related="invoice_line_id.price_subtotal",
        currency_field="currency_id",
        readonly=True,
        store=True,
    )

    currency_id = fields.Many2one(
        "res.currency",
        related="invoice_line_id.currency_id",
        readonly=True,
        store=True,
    )

    account_id = fields.Many2one(
        "account.account",
        string="Account",
        related="invoice_line_id.account_id",
        readonly=True,
        store=True,
    )

    percentage = fields.Float(
        string="Percentage",
        default=100.0,
    )

    allocated_amount = fields.Monetary(
        string="Allocated Amount",
        compute="_compute_allocated_amount",
        currency_field="currency_id",
        store=True,
    )

    @api.depends("subtotal", "percentage")
    def _compute_allocated_amount(self):
        for line in self:
            line.allocated_amount = (
                line.subtotal * line.percentage / 100.0
            )

    @api.constrains("invoice_line_id")
    def _check_invoice_line(self):
        for line in self:
            invoice_line = line.invoice_line_id

            if not invoice_line:
                continue

            bill = invoice_line.move_id

            if bill.move_type != "in_invoice" or bill.state != "posted":
                raise ValidationError(
                    _("Only invoice lines from posted vendor bills are allowed.")
                )

            if bill.company_id != line.bill_of_entry_id.company_id:
                raise ValidationError(
                    _("The vendor bill and Bill of Entry must belong to the same company.")
                )

    @api.constrains("percentage")
    def _check_percentage(self):
        for line in self:
            if line.percentage < 0 or line.percentage > 100:
                raise ValidationError(
                    _("Percentage must be between 0 and 100.")
                )

class BillOfEntryVendorBillLine(models.Model):
    _name = "bill.of.entry.vendor.bill.line"
    _description = "Bill of Entry Vendor Bill Details"
    _order = "id"

    bill_of_entry_id = fields.Many2one(
        "bill.of.entry",
        string="Bill of Entry",
        required=True,
        ondelete="cascade",
    )

    company_id = fields.Many2one(
        related="bill_of_entry_id.company_id",
        store=True,
        readonly=True,
    )

    company_currency_id = fields.Many2one(
        related="bill_of_entry_id.currency_id",
        readonly=True,
    )

    move_id = fields.Many2one(
        "account.move",
        string="Vendor Bill",
        required=True,
        check_company=True,
        ondelete="restrict",
    )

    name = fields.Char(
        string="Bill Number",
        related="move_id.name",
        readonly=True,
    )

    ref = fields.Char(
        string="Bill Reference",
        related="move_id.ref",
        readonly=True,
    )

    partner_id = fields.Many2one(
        "res.partner",
        string="Supplier",
        related="move_id.partner_id",
        readonly=True,
    )

    invoice_date = fields.Date(
        string="Invoice Date",
        related="move_id.invoice_date",
        readonly=True,
    )

    currency_id = fields.Many2one(
        "res.currency",
        related="move_id.currency_id",
        readonly=True,
    )

    account_id = fields.Many2one(
        "account.account",
        string="Account",
        compute="_compute_account_id",
        store=True,
        readonly=True,
    )

    amount_total = fields.Monetary(
        string="Total Amount",
        related="move_id.amount_total",
        currency_field="currency_id",
        readonly=True,
        store=True,
    )

    currency_rate = fields.Float(
        string="Currency Rate",
        digits=(16, 6),
        required=True,
    )

    total_aed = fields.Monetary(
        string="Total AED",
        compute="_compute_total_aed",
        store=True,
        currency_field="company_currency_id",
    )

    @api.depends("move_id.invoice_line_ids.account_id")
    def _compute_account_id(self):
        for record in self:
            account = False

            if record.move_id:
                product_lines = record.move_id.invoice_line_ids.filtered(
                    lambda line: (
                        line.display_type == "product"
                        and line.account_id
                    )
                )

                if product_lines:
                    account = product_lines[0].account_id

            record.account_id = account

    @api.depends("amount_total", "currency_rate")
    def _compute_total_aed(self):
        for record in self:
            if record.currency_rate:
                record.total_aed = (
                    record.amount_total / record.currency_rate
                )
            else:
                record.total_aed = 0.0

    @api.constrains("currency_rate")
    def _check_currency_rate(self):
        for record in self:
            if record.currency_rate <= 0:
                raise ValidationError(
                    _("Currency rate must be greater than zero.")
                )

    @api.constrains("move_id", "bill_of_entry_id")
    def _check_vendor_bill(self):
        for record in self:
            bill = record.move_id

            if not bill:
                continue

            if bill.move_type != "in_invoice" or bill.state != "posted":
                raise ValidationError(
                    _("Only posted vendor bills are allowed.")
                )

            if bill.company_id != record.bill_of_entry_id.company_id:
                raise ValidationError(
                    _("Vendor bill and Bill of Entry must belong to the same company.")
                )

class BillOfEntryAdditionalSummary(models.Model):
    _name = "bill.of.entry.additional.summary"
    _description = "Bill of Entry Account Summary"
    _auto = False
    _order = "bill_of_entry_id, account_id"

    bill_of_entry_id = fields.Many2one(
        "bill.of.entry",
        string="Bill of Entry",
        readonly=True,
    )

    account_id = fields.Many2one(
        "account.account",
        string="Account",
        readonly=True,
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        readonly=True,
    )

    total_amount = fields.Monetary(
        string="Combined Invoice Amount",
        currency_field="currency_id",
        readonly=True,
    )

    total_allocated_amount = fields.Monetary(
        string="Combined Allocated Amount",
        currency_field="currency_id",
        readonly=True,
    )

    detail_line_ids = fields.Many2many(
        "bill.of.entry.additional.line",
        string="Invoice Line Details",
        compute="_compute_detail_line_ids",
    )

    @api.depends("bill_of_entry_id", "account_id")
    def _compute_detail_line_ids(self):
        for record in self:
            record.detail_line_ids = self.env[
                "bill.of.entry.additional.line"
            ].search([
                ("bill_of_entry_id", "=", record.bill_of_entry_id.id),
                ("account_id", "=", record.account_id.id),
                ("currency_id", "=", record.currency_id.id),
            ])

    def init(self):
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW bill_of_entry_additional_summary AS (
                SELECT
                    MIN(line.id) AS id,
                    line.bill_of_entry_id AS bill_of_entry_id,
                    line.account_id AS account_id,
                    line.currency_id AS currency_id,
                    SUM(line.subtotal) AS total_amount,
                    SUM(line.allocated_amount) AS total_allocated_amount
                FROM bill_of_entry_additional_line line
                WHERE line.account_id IS NOT NULL
                GROUP BY
                    line.bill_of_entry_id,
                    line.account_id,
                    line.currency_id
            )
        """)

class BillOfEntryAccountSummary(models.Model):
    _name = "bill.of.entry.account.summary"
    _description = "Bill of Entry Account Allocation Summary"
    _auto = False
    _order = "account_id"

    bill_of_entry_id = fields.Many2one(
        "bill.of.entry",
        string="Bill of Entry",
        readonly=True,
    )

    account_id = fields.Many2one(
        "account.account",
        string="Account",
        readonly=True,
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        readonly=True,
    )

    allocated_amount = fields.Monetary(
        string="Total Allocated Amount",
        currency_field="currency_id",
        readonly=True,
    )

    def init(self):
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW bill_of_entry_account_summary AS (
                SELECT
                    MIN(line.id) AS id,
                    line.bill_of_entry_id,
                    line.account_id,
                    line.currency_id,
                    SUM(line.allocated_amount) AS allocated_amount
                FROM bill_of_entry_additional_line line
                WHERE line.account_id IS NOT NULL
                GROUP BY
                    line.bill_of_entry_id,
                    line.account_id,
                    line.currency_id
            )
        """)

class BillOfEntryAdditionalBill(models.Model):
    _name = "bill.of.entry.additional.bill"
    _description = "Bill of Entry Additional Vendor Bill"

    bill_of_entry_id = fields.Many2one(
        "bill.of.entry",
        required=True,
        ondelete="cascade",
    )

    move_id = fields.Many2one(
        "account.move",
        string="Vendor Bill",
        required=True,
        check_company=True,
        domain=[
            ("move_type", "=", "in_invoice"),
            ("state", "=", "posted"),
        ],
    )

    partner_id = fields.Many2one(
        "res.partner",
        string="Vendor",
        related="move_id.partner_id",
        store=True,
        readonly=True,
    )

    company_id = fields.Many2one(
        related="bill_of_entry_id.company_id",
        store=True,
    )

    account_line_ids = fields.One2many(
        "bill.of.entry.additional.account.line",
        "additional_bill_id",
        string="Account Allocations",
    )

    @api.onchange("move_id")
    def _onchange_move_id(self):
        for record in self:
            record.account_line_ids = [fields.Command.clear()]

            if not record.move_id:
                continue

            move = record.move_id

            if move.state != "posted" or move.move_type != "in_invoice":
                record.move_id = False
                return {
                    "warning": {
                        "title": _("Invalid Vendor Bill"),
                        "message": _("Please select a posted Vendor Bill."),
                    }
                }

            account_totals = {}

            for line in move.invoice_line_ids:
                if line.display_type != "product" or not line.account_id:
                    continue

                account_id = line.account_id.id

                account_totals[account_id] = (
                    account_totals.get(account_id, 0.0)
                    + line.price_subtotal
                )

            commands = []

            for account_id, subtotal in account_totals.items():
                commands.append(
                    fields.Command.create({
                        "account_id": account_id,
                        "percentage": 100.0,
                    })
                )

            record.account_line_ids = commands

class BillOfEntryAdditionalAccountLine(models.Model):
    _name = "bill.of.entry.additional.account.line"
    _description = "Bill of Entry Additional Account Allocation"

    additional_bill_id = fields.Many2one(
        "bill.of.entry.additional.bill",
        string="Additional Bill",
        required=True,
        ondelete="cascade",
    )

    bill_of_entry_id = fields.Many2one(
        "bill.of.entry",
        string="Bill of Entry",
        related="additional_bill_id.bill_of_entry_id",
        store=True,
        readonly=True,
    )

    move_id = fields.Many2one(
        "account.move",
        string="Vendor Bill",
        related="additional_bill_id.move_id",
        store=True,
    )

    account_id = fields.Many2one(
        "account.account",
        string="Account",
        required=True,
    )

    currency_id = fields.Many2one(
        related="move_id.currency_id",
        store=True,
    )

    subtotal = fields.Monetary(
        string="Account Subtotal",
        currency_field="currency_id",
        compute="_compute_subtotal",
        store=True,
    )

    percentage = fields.Float(
        string="Percentage",
        default=100.0,
    )

    allocated_amount = fields.Monetary(
        string="Allocated Amount",
        currency_field="currency_id",
        compute="_compute_allocated_amount",
        store=True,
    )

    @api.depends(
        "move_id.invoice_line_ids.price_subtotal",
        "move_id.invoice_line_ids.account_id",
        "account_id",
    )
    def _compute_subtotal(self):
        for record in self:
            amount = 0.0

            if record.move_id and record.account_id:
                lines = record.move_id.invoice_line_ids.filtered(
                    lambda line: (
                        line.display_type == "product"
                        and line.account_id == record.account_id
                    )
                )
                amount = sum(lines.mapped("price_subtotal"))

            record.subtotal = amount

    @api.depends("subtotal", "percentage")
    def _compute_allocated_amount(self):
        for record in self:
            record.allocated_amount = (
                record.subtotal * record.percentage / 100.0
            )

    @api.constrains("percentage")
    def _check_percentage(self):
        for record in self:
            if not 0 <= record.percentage <= 100:
                raise ValidationError(
                    _("Percentage must be between 0 and 100.")
                )


