from odoo import fields, models


class HrPayslip(models.Model):
    _inherit = "hr.payslip"

    skip_loan_deduction = fields.Boolean(
        string="Skip Loan Deduction",
        default=False,
        help="Enable to skip loan/advance deduction rules for this payslip.",
    )
