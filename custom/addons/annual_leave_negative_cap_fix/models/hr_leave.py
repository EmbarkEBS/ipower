from odoo import models


class HrLeave(models.Model):
    _inherit = "hr.leave"

    def _check_validity(self):
        """Run standard validity checks with the employee company available.

        In a multi-company database, a leave can be created while the active
        company differs from the employee's company. Odoo's allocation
        lookup may then run with an incomplete allowed_company_ids context.

        This method does not bypass allocation checks or the negative cap.
        It only makes the companies of employees on this leave recordset
        available to the standard Odoo validation method.
        """
        negative_cap_leaves = self.filtered(
            lambda leave: (
                leave.holiday_status_id
                and leave.holiday_status_id.requires_allocation
                and leave.holiday_status_id.allows_negative
                and leave.employee_id
                and leave.employee_id.company_id
            )
        )

        if not negative_cap_leaves:
            return super()._check_validity()

        allowed_company_ids = set(
            self.env.context.get("allowed_company_ids")
            or self.env.companies.ids
        )
        allowed_company_ids.update(
            negative_cap_leaves.mapped("employee_id.company_id").ids
        )

        return super(
            HrLeave,
            self.with_context(
                allowed_company_ids=list(allowed_company_ids)
            ),
        )._check_validity()
