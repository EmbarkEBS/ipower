from collections import defaultdict

from odoo import models, _
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_compare


class HrLeave(models.Model):
    _inherit = "hr.leave"

    def _check_validity(self):
        # Separate leave types using negative cap from standard leave types.
        negative_cap_leaves = self.filtered(
            lambda leave: (
                leave.holiday_status_id
                and leave.holiday_status_id.requires_allocation
                and leave.holiday_status_id.allows_negative
            )
        )

        standard_leaves = self - negative_cap_leaves

        # Keep standard Odoo validation for all other leave types.
        if standard_leaves:
            super(HrLeave, standard_leaves)._check_validity()

        if not negative_cap_leaves:
            return

        # Group requests by leave type and starting date.
        grouped_leaves = defaultdict(
            lambda: self.env["hr.leave"]
        )

        for leave in negative_cap_leaves:
            if leave.employee_id and leave.date_from:
                key = (
                    leave.holiday_status_id,
                    leave.date_from.date(),
                )
                grouped_leaves[key] |= leave

        for (leave_type, date_from), leaves in grouped_leaves.items():

            employees = leaves.employee_id

            # IMPORTANT:
            # Exclude the current leave records from the existing
            # balance calculation. This prevents an edited request
            # from being counted twice.
            allocation_type = leave_type.with_context(
                ignored_leave_ids=leaves.ids
            )

            allocation_data = allocation_type.get_allocation_data(
                employees,
                date_from,
            )

            for employee in employees:

                employee_data = allocation_data.get(employee)

                # An approved valid allocation is still mandatory.
                if not employee_data:
                    raise ValidationError(_(
                        "%(employee)s does not have a valid allocation "
                        "for the leave type %(leave_type)s to cover "
                        "that request.",
                        employee=employee.name,
                        leave_type=leave_type.name,
                    ))

                balance_data = employee_data[0][1]

                # Balance before the current request being validated.
                available_balance = balance_data.get(
                    "virtual_remaining_leaves",
                    0.0,
                )

                # Calculate the current request only once.
                current_requested_days = sum(
                    leaves.filtered(
                        lambda leave: leave.employee_id == employee
                    ).mapped("number_of_days")
                )

                resulting_balance = (
                    available_balance - current_requested_days
                )

                # Respect the configured negative cap.
                maximum_negative = (
                    leave_type.max_allowed_negative or 0.0
                )

                if float_compare(
                    resulting_balance,
                    -maximum_negative,
                    precision_digits=2,
                ) < 0:
                    raise ValidationError(_(
                        "%(employee)s does not have a valid allocation "
                        "for the leave type %(leave_type)s to cover "
                        "that request. "
                        "Resulting balance: %(balance)s days. "
                        "Maximum permitted negative balance: %(limit)s days.",
                        employee=employee.name,
                        leave_type=leave_type.name,
                        balance=round(resulting_balance, 2),
                        limit=maximum_negative,
                    ))

        # Preserve Odoo's mandatory-day validation.
        is_leave_user = self.env.user.has_group(
            "hr_holidays.group_hr_holidays_user"
        )

        if not is_leave_user and any(
            leave.has_mandatory_day
            for leave in negative_cap_leaves
        ):
            raise ValidationError(_(
                "You are not allowed to request time off on a Mandatory Day"
            ))
