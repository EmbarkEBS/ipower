from odoo import fields, models


class HrLeaveType(models.Model):
    _inherit = "hr.leave.type"

    is_calendar_day_leave = fields.Boolean(
        string="Count Calendar Days (Sandwich Rule)",
        default=False,
        help="Count total calendar days between start and end date once leave starts, including intervening weekends and public holidays.",
    )
    annual_leave_days = fields.Float(
        string="Annual Leave Entitlement (Days)",
        default=30.0,
        help="Annual entitlement (default 30 days), pro-rated by 30/365 for mid-year joiners.",
    )

    def get_allocation_data(self, employees, target_date=None):
        res = super().get_allocation_data(employees, target_date=target_date)
        check_date = target_date or fields.Date.context_today(self)
        for emp in employees:
            if emp not in res:
                continue
            updated_entries = []
            for entry in res[emp]:
                if not isinstance(entry, (list, tuple)) or len(entry) < 2:
                    updated_entries.append(entry)
                    continue

                first_item, data = entry[0], entry[1]
                tail = entry[2:]

                # Resolve leave_type record if first_item is a record or id/name
                if hasattr(first_item, "_name") and first_item._name == "hr.leave.type":
                    leave_type = first_item
                elif isinstance(first_item, int):
                    leave_type = self.browse(first_item)
                elif isinstance(data, dict) and data.get("id"):
                    leave_type = self.browse(data["id"])
                else:
                    leave_type = self.env["hr.leave.type"]

                if not leave_type or not leave_type.is_calendar_day_leave or not isinstance(data, dict):
                    updated_entries.append(entry)
                    continue

                allocs = self.env["hr.leave.allocation"].search(
                    [
                        ("employee_id", "=", emp.id),
                        ("holiday_status_id", "=", leave_type.id),
                        ("state", "=", "validate"),
                        ("date_from", "<=", check_date),
                    ],
                    order="date_from asc, id asc",
                )
                active_allocs = allocs.filtered(
                    lambda a: (not a.date_to or check_date <= a.date_to)
                    and (not a.carryover_expiry_date or check_date <= a.carryover_expiry_date)
                )
                total_max = sum(active_allocs.mapped("number_of_days"))

                earliest_start = min(active_allocs.mapped("date_from"), default=check_date)
                leaves = self.env["hr.leave"].search(
                    [
                        ("employee_id", "=", emp.id),
                        ("holiday_status_id", "=", leave_type.id),
                        ("state", "in", ("confirm", "validate1", "validate")),
                        ("request_date_from", ">=", earliest_start),
                    ],
                    order="request_date_from asc, id asc",
                )
                approved_taken = sum(
                    leaves.filtered(lambda l: l.state == "validate").mapped("number_of_days")
                )
                virtual_taken = sum(leaves.mapped("number_of_days"))

                remaining_to_consume = virtual_taken
                expiring_days = 0.0
                closest_expiry = False
                for alloc in active_allocs:
                    avail = float(alloc.number_of_days or 0.0)
                    used = min(avail, remaining_to_consume)
                    avail -= used
                    remaining_to_consume -= used
                    expiry = alloc.carryover_expiry_date or alloc.date_to
                    if avail > 0 and expiry:
                        if not closest_expiry or expiry < closest_expiry:
                            closest_expiry = expiry
                            expiring_days = avail
                        elif expiry == closest_expiry:
                            expiring_days += avail

                new_data = dict(data)
                new_data["max_leaves"] = round(total_max, 2)
                new_data["leaves_taken"] = round(approved_taken, 2)
                new_data["remaining_leaves"] = round(max(total_max - approved_taken, 0.0), 2)
                new_data["virtual_remaining_leaves"] = round(max(total_max - virtual_taken, 0.0), 2)
                if "closest_allocation_to_expire" in new_data and closest_expiry:
                    new_data["closest_allocation_to_expire"] = {
                        "remaining_leaves": round(expiring_days, 2),
                        "date_to": closest_expiry,
                    }

                rebuilt = (first_item, new_data) + tuple(tail)
                updated_entries.append(type(entry)(rebuilt) if isinstance(entry, tuple) else list(rebuilt))
            res[emp] = updated_entries
        return res