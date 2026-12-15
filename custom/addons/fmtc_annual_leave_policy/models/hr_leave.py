from datetime import datetime, time, timedelta
import pytz

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class HrLeave(models.Model):
    _inherit = "hr.leave"

    as_of_check_date = fields.Date(
        string="Balance Check Date",
        help="Optional date used to evaluate leave balance and carryover expiry when applying leave.",
    )

    def _is_calendar_day_policy(self):
        self.ensure_one()
        return bool(self.holiday_status_id and self.holiday_status_id.is_calendar_day_leave)

    def _get_schedule_and_tz(self):
        self.ensure_one()
        calendar = (
            self.employee_id.resource_calendar_id
            or self.env.company.resource_calendar_id
        )
        tz_name = (
            (calendar and calendar.tz)
            or self.employee_id.tz
            or self.env.user.tz
            or "UTC"
        )
        try:
            tz_obj = pytz.timezone(tz_name)
        except Exception:
            tz_obj = pytz.UTC
        return calendar, tz_obj

    def _get_schedule_day_bounds(self, target_date, calendar):
        """Return `(start_float_hour, end_float_hour, is_working_day)` dynamically from
        the employee's working schedule (`resource.calendar.attendance_ids`) for `target_date`.
        For annual leave, if a day has attendance entries (even half-day like Saturday),
        it spans from the earliest start hour to the latest end hour of that day so the
        employee is absent for the full working day.
        """
        if not calendar or not getattr(calendar, "attendance_ids", False):
            return (8.5, 17.5, True)

        dayofweek = str(target_date.weekday())
        attendances = calendar.attendance_ids.filtered(
            lambda att: att.dayofweek == dayofweek
            and (not getattr(att, "date_from", False) or att.date_from <= target_date)
            and (not getattr(att, "date_to", False) or target_date <= att.date_to)
        )
        if not attendances:
            return (8.5, 17.5, False)

        work_atts = attendances.filtered(
            lambda att: getattr(att, "day_period", False) != "break"
        ) or attendances
        start_hour = min(float(att.hour_from or 8.5) for att in work_atts)
        end_hour = max(float(att.hour_to or 17.5) for att in work_atts)
        if end_hour <= start_hour:
            end_hour = start_hour + 8.0
        return (start_hour, end_hour, True)

    @staticmethod
    def _float_hour_to_time(hour_val):
        total_minutes = max(0, int(round(float(hour_val) * 60)))
        hours = min(23, total_minutes // 60)
        minutes = total_minutes % 60
        return time(hours, minutes, 0)

    def _get_adjusted_calendar_bounds(self):
        """Compute dynamic `(start_date, end_date, start_dt_utc, end_dt_utc, day_count)`
        for calendar-day annual leave.
        """
        self.ensure_one()
        d_from = self.request_date_from or (
            fields.Date.context_today(self, self.date_from) if self.date_from else False
        )
        d_to = self.request_date_to or (
            fields.Date.context_today(self, self.date_to) if self.date_to else False
        )
        if not d_from or not d_to or d_to < d_from:
            return (False, False, False, False, 0.0)

        calendar, tz_obj = self._get_schedule_and_tz()

        eff_from = d_from
        while eff_from <= d_to:
            _, _, is_work = self._get_schedule_day_bounds(eff_from, calendar)
            if is_work:
                break
            eff_from += timedelta(days=1)

        eff_to = d_to
        while eff_to >= eff_from:
            _, _, is_work = self._get_schedule_day_bounds(eff_to, calendar)
            if is_work:
                break
            eff_to -= timedelta(days=1)

        if eff_to < eff_from:
            return (False, False, False, False, 0.0)

        if self.request_unit_half and eff_from == eff_to:
            day_count = 0.5
        else:
            day_count = float((eff_to - eff_from).days + 1)

        start_hour, _, _ = self._get_schedule_day_bounds(eff_from, calendar)
        _, end_hour, _ = self._get_schedule_day_bounds(eff_to, calendar)

        start_naive = datetime.combine(
            eff_from, self._float_hour_to_time(start_hour)
        )
        end_naive = datetime.combine(
            eff_to, self._float_hour_to_time(end_hour)
        )
        start_local = (
            tz_obj.localize(start_naive)
            if hasattr(tz_obj, "localize")
            else start_naive.replace(tzinfo=tz_obj)
        )
        end_local = (
            tz_obj.localize(end_naive)
            if hasattr(tz_obj, "localize")
            else end_naive.replace(tzinfo=tz_obj)
        )

        start_utc = start_local.astimezone(pytz.UTC).replace(tzinfo=None)
        end_utc = end_local.astimezone(pytz.UTC).replace(tzinfo=None)
        return (eff_from, eff_to, start_utc, end_utc, day_count)

    def _get_calendar_day_count(self):
        self.ensure_one()
        _, _, _, _, day_count = self._get_adjusted_calendar_bounds()
        return day_count

    def _apply_calendar_day_values(self, sync_datetimes=False):
        if self.env.context.get("skip_calendar_leave_sync"):
            return

        for leave in self:
            if not leave._is_calendar_day_policy():
                continue
            eff_from, eff_to, start_utc, end_utc, days = leave._get_adjusted_calendar_bounds()
            if not days:
                continue

            calendar, _ = leave._get_schedule_and_tz()
            hours_per_day = (calendar and calendar.hours_per_day) or 8.0

            vals_to_set = {}
            if sync_datetimes:
                if start_utc and leave.date_from != start_utc:
                    vals_to_set["date_from"] = start_utc
                if end_utc and leave.date_to != end_utc:
                    vals_to_set["date_to"] = end_utc

            if leave.number_of_days != days:
                vals_to_set["number_of_days"] = days
            if "number_of_hours" in leave._fields:
                target_hours = days * hours_per_day
                if leave.number_of_hours != target_hours:
                    vals_to_set["number_of_hours"] = target_hours
            if "number_of_days_display" in leave._fields and leave.number_of_days_display != days:
                vals_to_set["number_of_days_display"] = days
            if "duration_display" in leave._fields:
                if days == 0.5:
                    target_disp = "0.5 days"
                elif days == 1.0:
                    target_disp = "1 day"
                else:
                    qty = int(days) if float(days).is_integer() else days
                    target_disp = f"{qty} days"
                if leave.duration_display != target_disp:
                    vals_to_set["duration_display"] = target_disp

            if vals_to_set:
                leave.with_context(skip_calendar_leave_sync=True).write(vals_to_set)

    def _get_duration(self, *args, **kwargs):
        self.ensure_one()
        if self._is_calendar_day_policy():
            days = self._get_calendar_day_count()
            calendar = (
                kwargs.get("resource_calendar")
                or self.employee_id.resource_calendar_id
                or self.env.company.resource_calendar_id
            )
            hours_per_day = (calendar and calendar.hours_per_day) or 8.0
            return (days, days * hours_per_day)
        return super()._get_duration(*args, **kwargs)

    @api.depends(
        "date_from",
        "date_to",
        "request_date_from",
        "request_date_to",
        "request_unit_half",
        "holiday_status_id",
        "holiday_status_id.is_calendar_day_leave",
    )
    def _compute_number_of_days(self):
        super()._compute_number_of_days()
        self._apply_calendar_day_values(sync_datetimes=False)

    @api.depends(
        "date_from",
        "date_to",
        "request_date_from",
        "request_date_to",
        "number_of_days",
        "request_unit_half",
        "holiday_status_id",
        "holiday_status_id.is_calendar_day_leave",
    )
    def _compute_number_of_days_display(self):
        if hasattr(super(), "_compute_number_of_days_display"):
            super()._compute_number_of_days_display()
        self._apply_calendar_day_values(sync_datetimes=False)

    @api.depends(
        "date_from",
        "date_to",
        "request_date_from",
        "request_date_to",
        "number_of_days",
        "request_unit_half",
        "holiday_status_id",
        "holiday_status_id.is_calendar_day_leave",
    )
    def _compute_duration_display(self):
        if hasattr(super(), "_compute_duration_display"):
            super()._compute_duration_display()
        self._apply_calendar_day_values(sync_datetimes=False)

    @api.onchange(
        "date_from",
        "date_to",
        "request_date_from",
        "request_date_to",
        "request_unit_half",
        "holiday_status_id",
        "employee_id",
    )
    def _onchange_calendar_leave_days(self):
        self._apply_calendar_day_values(sync_datetimes=True)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._apply_calendar_day_values(sync_datetimes=True)
        return records

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get("skip_calendar_leave_sync") and any(
            k in vals
            for k in (
                "request_date_from",
                "request_date_to",
                "request_unit_half",
                "holiday_status_id",
                "employee_id",
            )
        ):
            self._apply_calendar_day_values(sync_datetimes=True)
        return res

    @api.constrains(
        "employee_id",
        "holiday_status_id",
        "request_date_from",
        "request_date_to",
        "as_of_check_date",
        "state",
    )
    def _check_calendar_leave_overlap_and_balance(self):
        for leave in self:
            if leave.state in ("cancel", "refuse"):
                continue
            if not (
                leave._is_calendar_day_policy()
                and leave.request_date_from
                and leave.request_date_to
            ):
                continue

            overlapping = self.search(
                [
                    ("id", "!=", leave.id),
                    ("employee_id", "=", leave.employee_id.id),
                    ("state", "not in", ("cancel", "refuse")),
                    ("request_date_from", "<=", leave.request_date_to),
                    ("request_date_to", ">=", leave.request_date_from),
                ],
                limit=1,
            )
            if overlapping:
                raise ValidationError(
                    _(
                        "You have already applied for or taken leave (%s) from %s to %s. "
                        "Overlapping leave requests are not allowed."
                    )
                    % (
                        overlapping.holiday_status_id.display_name,
                        overlapping.request_date_from,
                        overlapping.request_date_to,
                    )
                )

            eval_date = leave.as_of_check_date or leave.request_date_from
            allocations = self.env["hr.leave.allocation"].search(
                [
                    ("employee_id", "=", leave.employee_id.id),
                    ("holiday_status_id", "=", leave.holiday_status_id.id),
                    ("state", "=", "validate"),
                    ("date_from", "<=", eval_date),
                ]
            )
            active_allocations = allocations.filtered(
                lambda a: (not a.date_to or eval_date <= a.date_to)
                and (not a.carryover_expiry_date or eval_date <= a.carryover_expiry_date)
            )
            total_allocated = sum(active_allocations.mapped("number_of_days"))

            earliest_start = min(
                active_allocations.mapped("date_from"), default=leave.request_date_from
            )
            taken_leaves = self.search(
                [
                    ("id", "!=", leave.id),
                    ("employee_id", "=", leave.employee_id.id),
                    ("holiday_status_id", "=", leave.holiday_status_id.id),
                    ("state", "in", ("confirm", "validate1", "validate")),
                    ("request_date_from", ">=", earliest_start),
                ]
            )
            already_used = sum(taken_leaves.mapped("number_of_days"))
            remaining_balance = total_allocated - already_used

            if leave.number_of_days > remaining_balance:
                raise ValidationError(
                    _(
                        "Insufficient %s balance as of %s. You requested %.2f day(s), "
                        "but only %.2f day(s) remain available."
                    )
                    % (
                        leave.holiday_status_id.display_name,
                        eval_date,
                        leave.number_of_days,
                        max(remaining_balance, 0.0),
                    )
                )