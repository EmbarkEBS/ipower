from odoo import _, api, models
from odoo.exceptions import ValidationError


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    @api.constrains(
        'state',
        'number_of_days',
        'holiday_status_id',
        'employee_id',
        'date_from',
        'date_to',
        'request_date_from',
        'request_date_to',
    )
    def _check_allocation_balance_on_save(self):
        for record in self:
            emp = record.employee_id
            if not emp or record.state in ('cancel', 'refuse'):
                continue

            leave_type = record.holiday_status_id
            if not leave_type.requires_allocation:
                continue

            req_date = record.request_date_from or (
                record.date_from.date() if record.date_from else False
            )

            # 1. Sum all validated allocations valid on the requested leave start date
            alloc_domain = [
                ('employee_id', '=', emp.id),
                ('holiday_status_id', '=', leave_type.id),
                ('state', '=', 'validate'),
            ]
            if req_date:
                alloc_domain += [
                    '|', ('date_from', '=', False), ('date_from', '<=', req_date),
                    '|', ('date_to', '=', False), ('date_to', '>=', req_date),
                ]
            allocations = self.env['hr.leave.allocation'].search(alloc_domain)
            total_allocated = sum(allocations.mapped('number_of_days'))

            # 2. Sum all active leaves (To Approve, Second Approval, Approved)
            active_leaves = self.env['hr.leave'].search([
                ('employee_id', '=', emp.id),
                ('holiday_status_id', '=', leave_type.id),
                ('state', 'in', ['confirm', 'validate1', 'validate']),
            ])
            total_used = sum(active_leaves.mapped('number_of_days'))

            if total_used > total_allocated:
                raise ValidationError(_(
                    "%(employee)s does not have a valid allocation for the leave type "
                    "%(leave_type)s to cover that request.",
                    employee=emp.name,
                    leave_type=leave_type.name,
                ))
