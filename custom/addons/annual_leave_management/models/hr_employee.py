from odoo import fields, models


class HrEmployee(models.Model):

    _inherit = "hr.employee"

    annual_leave_cycle_ids = fields.One2many(
        "annual.leave.cycle",
        "employee_id",
        string="Annual Leave History",
    )