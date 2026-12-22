from odoo import api, fields, models, _


class AnnualLeaveSettlement(models.Model):

    _name = "annual.leave.settlement"
    _description = "Annual Leave Final Settlement"
    _order = "id desc"

    name = fields.Char(
        string="Reference",
        required=True,
        default="New",
        copy=False,
    )

    employee_id = fields.Many2one(
        "hr.employee",
        required=True,
    )

    company_id = fields.Many2one(
        related="employee_id.company_id",
        store=True,
    )

    config_id = fields.Many2one(
        "annual.leave.config",
        required=True,
    )

    settlement_date = fields.Date(
        default=fields.Date.context_today,
        required=True,
    )

    country_policy = fields.Selection(
        related="config_id.country_policy",
        store=True,
    )

    currency_id = fields.Many2one(
        related="company_id.currency_id",
    )

    basic_wage = fields.Monetary(
        string="Basic Wage",
        currency_field="currency_id",
        required=True,
    )

    closing_leave_days = fields.Integer(
        string="Outstanding Leave Days",
        compute="_compute_settlement",
        store=True,
    )

    daily_wage = fields.Monetary(
        compute="_compute_settlement",
        currency_field="currency_id",
        store=True,
    )

    settlement_amount = fields.Monetary(
        compute="_compute_settlement",
        currency_field="currency_id",
        store=True,
    )

    settlement_type = fields.Selection(
        [
            ("pay", "Leave Encashment"),
            ("deduct", "Negative Leave Adjustment"),
            ("none", "No Adjustment"),
        ],
        compute="_compute_settlement",
        store=True,
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("approved", "Approved"),
            ("cancelled", "Cancelled"),
        ],
        default="draft",
    )

    @api.depends(
        "employee_id",
        "settlement_date",
        "basic_wage",
        "config_id",
    )
    def _compute_settlement(self):

        for record in self:

            balance = 0

            if record.employee_id and record.settlement_date:

                cycles = self.env[
                    "annual.leave.cycle"
                ].search([
                    ("employee_id", "=", record.employee_id.id),
                    ("state", "in", ["processed", "closed"]),
                    ("year", "<=", record.settlement_date.year),
                ])

                if cycles:
                    latest = cycles.sorted(
                        lambda c: c.year,
                        reverse=True,
                    )[:1]

                    balance = latest.closing_balance

            record.closing_leave_days = balance

            divisor = (
                record.config_id.settlement_daily_divisor
                or 30
            )

            record.daily_wage = (
                record.basic_wage / divisor
                if divisor
                else 0
            )

            record.settlement_amount = (
                abs(balance) * record.daily_wage
            )

            if balance > 0:
                record.settlement_type = "pay"

            elif balance < 0:
                record.settlement_type = "deduct"

            else:
                record.settlement_type = "none"

    def action_approve(self):

        for record in self:
            record.state = "approved"

        return True

    def action_cancel(self):

        for record in self:
            record.state = "cancelled"

        return True