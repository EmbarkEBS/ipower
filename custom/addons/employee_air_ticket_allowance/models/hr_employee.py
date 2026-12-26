from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    air_ticket_allowance = fields.Float(
        string="Air Ticket Allowance (Monthly)",
        default=0.0,
        digits=(16, 2),
        groups="hr_payroll.group_hr_payroll_user",
        help="Monthly Air Ticket Allowance amount for this employee.",
    )
# from odoo import fields, models


# class HrEmployee(models.Model):
#     _inherit = "hr.employee"

#     air_ticket_allowance = fields.Float(
#         string="Air Ticket Allowance (Monthly)",
#         default=0.0,
#         digits=(16, 2),
#         help="Monthly Air Ticket Allowance amount for this employee.",
#     )
