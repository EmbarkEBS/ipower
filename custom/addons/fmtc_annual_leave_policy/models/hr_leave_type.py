from odoo import fields, models


class HrLeaveType(models.Model):
    _inherit = "hr.leave.type"

    is_calendar_day_leave = fields.Boolean(
        string="Calendar Day Leave Policy",
        default=False,
        help="Count leave duration using calendar days (sandwich rule) instead of only working days.",
    )
    annual_leave_days = fields.Float(
        string="Annual Leave Entitlement (Days)",
        default=30.0,
        help="Full-year entitlement granted per employee (pro-rated for mid-year joiners).",
    )
    allow_next_year_borrow = fields.Boolean(
        string="Allow Borrowing from Next Year",
        default=False,
        help="Allow employees to borrow leave days from next year's entitlement when current balance is exhausted.",
    )
    max_next_year_borrow_days = fields.Float(
        string="Max Borrow from Next Year (Days)",
        default=30.0,
        help="Maximum number of days an employee can borrow from next year's entitlement.",
    )
