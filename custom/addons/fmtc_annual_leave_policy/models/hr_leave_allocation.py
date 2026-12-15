from datetime import date
from odoo import api, fields, models


class HrLeaveAllocation(models.Model):
    _inherit = "hr.leave.allocation"

    leave_grant_year = fields.Integer(
        string="Grant Year",
        index=True,
        help="Calendar year in which this annual leave allocation was granted.",
    )
    carryover_expiry_date = fields.Date(
        string="Carryover Expiry Date",
        index=True,
        help="Date after which any unused days from this grant year expire (end of the following year).",
    )

    @api.depends("employee_id", "holiday_status_id", "number_of_days", "date_from", "date_to", "state")
    def _compute_leaves(self):
        calendar_allocs = self.filtered(
            lambda a: a.holiday_status_id and a.holiday_status_id.is_calendar_day_leave
        )
        other_allocs = self - calendar_allocs
        if other_allocs:
            super(HrLeaveAllocation, other_allocs)._compute_leaves()

        grouped = {}
        for alloc in calendar_allocs:
            key = (alloc.employee_id.id, alloc.holiday_status_id.id)
            grouped.setdefault(key, self.env["hr.leave.allocation"])
            grouped[key] |= alloc

        for (emp_id, lt_id), alloc_group in grouped.items():
            all_emp_allocs = self.search(
                [
                    ("employee_id", "=", emp_id),
                    ("holiday_status_id", "=", lt_id),
                    ("state", "=", "validate"),
                ],
                order="date_from asc, id asc",
            )
            earliest_start = min(all_emp_allocs.mapped("date_from"), default=False)
            domain = [
                ("employee_id", "=", emp_id),
                ("holiday_status_id", "=", lt_id),
                ("state", "in", ("confirm", "validate1", "validate")),
            ]
            if earliest_start:
                domain.append(("request_date_from", ">=", earliest_start))
            leaves = self.env["hr.leave"].search(domain, order="request_date_from asc, id asc")

            approved_pool = sum(
                leaves.filtered(lambda l: l.state == "validate").mapped("number_of_days")
            )
            virtual_pool = sum(leaves.mapped("number_of_days"))

            for alloc in all_emp_allocs:
                cap = float(alloc.number_of_days or 0.0)
                taken_approved = min(cap, approved_pool)
                approved_pool -= taken_approved

                taken_virtual = min(cap, virtual_pool)
                virtual_pool -= taken_virtual

                if alloc in alloc_group:
                    alloc.leaves_taken = round(taken_approved, 2)
                    alloc.max_leaves = round(cap, 2)
                    if "virtual_remaining_leaves" in alloc._fields:
                        alloc.virtual_remaining_leaves = round(max(cap - taken_virtual, 0.0), 2)

            for alloc in alloc_group - all_emp_allocs:
                alloc.leaves_taken = 0.0
                alloc.max_leaves = round(float(alloc.number_of_days or 0.0), 2)
                if "virtual_remaining_leaves" in alloc._fields:
                    alloc.virtual_remaining_leaves = alloc.max_leaves

    @staticmethod
    def _get_employee_join_date(emp):
        """Resolve the employee's joining date from available Odoo HR/contract fields."""
        for field_name in (
            "first_contract_date",
            "date_start",
            "joining_date",
        ):
            val = getattr(emp, field_name, False)
            if val:
                return val
        contract = getattr(emp, "contract_id", False)
        if contract and getattr(contract, "date_start", False):
            return contract.date_start
        return False

    @staticmethod
    def _compute_prorated_year_days(join_date, year, full_days=30.0):
        year_start = date(year, 1, 1)
        year_end = date(year, 12, 31)
        if not join_date or join_date > year_end:
            return 0.0
        if join_date <= year_start:
            return round(float(full_days), 2)
        remaining_days = (year_end - join_date).days + 1
        days_in_year = (year_end - year_start).days + 1
        return round((float(full_days) * remaining_days) / days_in_year, 2)

    @api.model
    def _expire_old_carryover_allocations(self, as_of_date):
        """Zero out remaining days on allocations whose carryover window ended before `as_of_date`."""
        expired_allocs = self.search(
            [
                ("holiday_status_id.is_calendar_day_leave", "=", True),
                ("state", "=", "validate"),
                ("carryover_expiry_date", "!=", False),
                ("carryover_expiry_date", "<", as_of_date),
                ("number_of_days", ">", 0.0),
            ]
        )
        for alloc in expired_allocs:
            alloc.write({"number_of_days": 0.0})

    @api.model
    def _cron_grant_start_of_year_annual_leave(self, target_date=None):
        """Create/backfill per-employee annual leave allocations from each employee's
        joining date through `run_date`'s year:
        - Each active year gets `annual_leave_days` (default 30), pro-rated by (remaining_days / days_in_year)
          in the employee's joining calendar year (30/365 rule).
        - Each grant is valid through Dec 31 of `year + 1` (1-year carryforward) and expires after that.
        """
        run_date = target_date or fields.Date.context_today(self)
        current_year = run_date.year

        self._expire_old_carryover_allocations(date(current_year, 1, 1))

        leave_types = self.env["hr.leave.type"].search(
            [("is_calendar_day_leave", "=", True)]
        )
        if not leave_types:
            return

        employees = self.env["hr.employee"].search([("active", "=", True)])
        for leave_type in leave_types:
            base_days = leave_type.annual_leave_days or 30.0
            for emp in employees:
                join_date = self._get_employee_join_date(emp)
                if not join_date or join_date > run_date:
                    continue

                start_year = join_date.year
                for year in range(start_year, current_year + 1):
                    year_start = date(year, 1, 1)
                    year_end = date(year, 12, 31)
                    next_year_end = date(year + 1, 12, 31)

                    if join_date > year_end:
                        continue

                    existing = self.search_count(
                        [
                            ("employee_id", "=", emp.id),
                            ("holiday_status_id", "=", leave_type.id),
                            ("leave_grant_year", "=", year),
                            ("state", "!=", "refuse"),
                        ]
                    )
                    if existing:
                        continue

                    effective_start = max(year_start, join_date)
                    days_to_grant = self._compute_prorated_year_days(
                        join_date=join_date,
                        year=year,
                        full_days=base_days,
                    )
                    if days_to_grant <= 0.0:
                        continue

                    alloc = self.create(
                        {
                            "name": f"{leave_type.name} {year} - {emp.name}",
                            "employee_id": emp.id,
                            "holiday_status_id": leave_type.id,
                            "allocation_type": "regular",
                            "number_of_days": days_to_grant,
                            "date_from": effective_start,
                            "date_to": next_year_end,
                            "leave_grant_year": year,
                            "carryover_expiry_date": next_year_end,
                        }
                    )
                    if hasattr(alloc, "action_validate"):
                        alloc.action_validate()
