from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    air_ticket_allowance = fields.Float(
        string="Air Ticket Allowance (Monthly)",
        default=0.0,
        digits=(16, 2),
        help="Monthly Air Ticket Allowance amount for this employee.",
        groups="hr.group_hr_user",
    )
