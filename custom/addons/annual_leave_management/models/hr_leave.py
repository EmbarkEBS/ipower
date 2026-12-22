from odoo import models


class HrLeave(models.Model):

    _inherit = "hr.leave"

    def action_validate(self):

        result = super().action_validate()

        for leave in self:

            config = self.env[
                "annual.leave.config"
            ].sudo().search([
                ("company_id", "=", leave.employee_id.company_id.id),
                ("leave_type_id", "=", leave.holiday_status_id.id),
                ("active", "=", True),
            ], limit=1)

            if not config:
                continue

            cycle = self.env[
                "annual.leave.cycle"
            ].sudo().search([
                ("employee_id", "=", leave.employee_id.id),
                ("leave_type_id", "=", leave.holiday_status_id.id),
                ("year", "=", leave.request_date_from.year),
                ("state", "=", "processed"),
            ], limit=1)

            if cycle:
                cycle.action_recompute_balance()

        return result