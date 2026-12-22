from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class AnnualLeaveConfig(models.Model):
    _name = "annual.leave.config"
    _description = "Annual Leave Configuration"

    name = fields.Char(
        string="Name",
        required=True,
        default="Annual Leave Policy",
    )

    active = fields.Boolean(default=True)

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
    )

    country_policy = fields.Selection(
        [
            ("uae", "UAE"),
            ("oman", "Oman"),
        ],
        string="Country Policy",
        required=True,
    )

    leave_type_id = fields.Many2one(
        "hr.leave.type",
        string="Annual Leave Type",
        required=True,
    )

    annual_days = fields.Integer(
        string="Annual Entitlement",
        default=30,
        required=True,
    )

    carry_forward = fields.Boolean(
        string="Allow Carry Forward",
        default=True,
    )

    carry_forward_expiry = fields.Date(
        string="Carry Forward Expiry",
    )

    negative_balance_enabled = fields.Boolean(
        string="Allow Negative Balance",
        default=True,
    )

    max_negative_days = fields.Integer(
        string="Maximum Negative Days",
        default=10,
    )

    rounding_method = fields.Selection(
        [
            ("half_up", "Round Half Up"),
            ("down", "Round Down"),
            ("up", "Round Up"),
        ],
        default="half_up",
        required=True,
    )

    calendar_day_counting = fields.Boolean(
        string="Calendar Day Calculation",
        default=True,
    )

    settlement_daily_divisor = fields.Integer(
        string="Settlement Daily Wage Divisor",
        default=30,
    )

    _sql_constraints = [
        (
            "company_leave_type_unique",
            "unique(company_id, leave_type_id)",
            "Only one configuration per company and leave type is allowed.",
        ),
    ]

    @api.constrains(
        "annual_days",
        "max_negative_days",
        "settlement_daily_divisor",
    )
    def _check_configuration(self):
        for record in self:
            if record.annual_days <= 0:
                raise ValidationError(
                    _("Annual entitlement must be greater than zero.")
                )

            if record.max_negative_days < 0:
                raise ValidationError(
                    _("Maximum negative days cannot be negative.")
                )

            if record.settlement_daily_divisor <= 0:
                raise ValidationError(
                    _("Settlement divisor must be greater than zero.")
                )