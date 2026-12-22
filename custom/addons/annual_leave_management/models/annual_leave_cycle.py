import calendar
import math

from datetime import date

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


def round_whole_days(value, method="half_up"):
    if method == "down":
        return math.floor(value)

    if method == "up":
        return math.ceil(value)

    # Conventional half-up rounding
    return math.floor(value + 0.5)


class AnnualLeaveCycle(models.Model):

    _name = "annual.leave.cycle"
    _description = "Annual Leave Ledger"
    _order = "year desc, employee_id"

    name = fields.Char(
        compute="_compute_name",
        store=True,
    )

    employee_id = fields.Many2one(
        "hr.employee",
        required=True,
        index=True,
        ondelete="cascade",
    )

    company_id = fields.Many2one(
        "res.company",
        required=True,
        index=True,
    )

    config_id = fields.Many2one(
        "annual.leave.config",
        required=True,
    )

    leave_type_id = fields.Many2one(
        "hr.leave.type",
        required=True,
    )

    year = fields.Integer(
        required=True,
        index=True,
    )

    period_start = fields.Date(required=True)
    period_end = fields.Date(required=True)

    joining_date = fields.Date()

    entitlement_days = fields.Integer(
        string="Annual Entitlement",
    )

    carry_forward_days = fields.Integer(
        string="Carry Forward",
    )

    negative_adjustment_days = fields.Integer(
        string="Previous Negative Balance",
    )

    approved_leave_days = fields.Integer(
        string="Leave Taken",
    )

    closing_balance = fields.Integer(
        string="Closing Balance",
    )

    allocation_id = fields.Many2one(
        "hr.leave.allocation",
        string="Annual Allocation",
        readonly=True,
        copy=False,
    )

    carry_forward_allocation_id = fields.Many2one(
        "hr.leave.allocation",
        string="Carry Forward Allocation",
        readonly=True,
        copy=False,
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("processed", "Processed"),
            ("closed", "Closed"),
        ],
        default="draft",
        required=True,
    )

    _sql_constraints = [
        (
            "employee_year_unique",
            "unique(employee_id, leave_type_id, year)",
            "Annual leave ledger already exists for this employee and year.",
        ),
    ]

    @api.depends("employee_id", "year")
    def _compute_name(self):
        for record in self:
            record.name = "%s - %s" % (
                record.employee_id.name or "",
                record.year,
            )

    def _get_employee_joining_date(self):
        self.ensure_one()

        employee = self.employee_id

        if "first_contract_date" in employee._fields:
            return employee.first_contract_date

        if employee.version_id:
            return employee.version_id.contract_date_start

        return False

    def _calculate_entitlement(self):
        self.ensure_one()

        start = self.period_start
        end = self.period_end

        joining_date = self._get_employee_joining_date()

        if joining_date and joining_date > start:
            start = joining_date

        if start > end:
            return 0

        total_year_days = (
            date(self.year + 1, 1, 1) -
            date(self.year, 1, 1)
        ).days

        eligible_days = (end - start).days + 1

        entitlement = (
            self.config_id.annual_days
            * eligible_days
            / total_year_days
        )

        return round_whole_days(
            entitlement,
            self.config_id.rounding_method,
        )

    def _get_previous_balance(self):
        self.ensure_one()

        previous = self.search([
            ("employee_id", "=", self.employee_id.id),
            ("leave_type_id", "=", self.leave_type_id.id),
            ("year", "=", self.year - 1),
            ("state", "in", ["processed", "closed"]),
        ], limit=1)

        return previous.closing_balance if previous else 0

    def _get_approved_leave_days(self):
        self.ensure_one()

        leaves = self.env["hr.leave"].sudo().search([
            ("employee_id", "=", self.employee_id.id),
            ("holiday_status_id", "=", self.leave_type_id.id),
            ("state", "=", "validate"),
            ("request_date_from", "<=", self.period_end),
            ("request_date_to", ">=", self.period_start),
        ])

        total = 0

        for leave in leaves:
            start = max(
                fields.Date.to_date(leave.request_date_from),
                self.period_start,
            )

            end = min(
                fields.Date.to_date(leave.request_date_to),
                self.period_end,
            )

            if start <= end:
                days = (end - start).days + 1

                if leave.request_unit_half:
                    days = 0.5

                total += days

        return round_whole_days(total, "half_up")

    def action_process(self):

        Allocation = self.env["hr.leave.allocation"].sudo()

        for record in self:

            if record.state != "draft":
                continue

            record.joining_date = (
                record._get_employee_joining_date()
            )

            record.entitlement_days = (
                record._calculate_entitlement()
            )

            previous_balance = (
                record._get_previous_balance()
            )

            # Positive balance is carried forward.
            record.carry_forward_days = (
                max(previous_balance, 0)
                if record.config_id.carry_forward
                else 0
            )

            # Negative balance reduces the new entitlement.
            record.negative_adjustment_days = min(
                previous_balance, 0
            )

            net_entitlement = max(
                record.entitlement_days
                + record.negative_adjustment_days,
                0,
            )

            record.approved_leave_days = (
                record._get_approved_leave_days()
            )

            record.closing_balance = (
                record.entitlement_days
                + record.carry_forward_days
                + record.negative_adjustment_days
                - record.approved_leave_days
            )

            if net_entitlement > 0:

                allocation = Allocation.create({
                    "name": _("Annual Leave %s") % record.year,
                    "holiday_status_id": record.leave_type_id.id,
                    "employee_id": record.employee_id.id,
                    "number_of_days": net_entitlement,
                    "allocation_type": "regular",
                    "date_from": record.period_start,
                    "date_to": record.period_end,
                })

                allocation.action_validate()

                record.allocation_id = allocation.id

            if record.carry_forward_days > 0:

                expiry = record.config_id.carry_forward_expiry

                if not expiry:
                    expiry = date(record.year, 12, 31)

                carry_forward = Allocation.create({
                    "name": _(
                        "Carry Forward from %s"
                    ) % (record.year - 1),

                    "holiday_status_id": record.leave_type_id.id,
                    "employee_id": record.employee_id.id,
                    "number_of_days": record.carry_forward_days,
                    "allocation_type": "regular",
                    "date_from": record.period_start,
                    "date_to": expiry,
                })

                carry_forward.action_validate()

                record.carry_forward_allocation_id = (
                    carry_forward.id
                )

            record.state = "processed"

        return True

    def action_recompute_balance(self):

        for record in self:

            record.approved_leave_days = (
                record._get_approved_leave_days()
            )

            record.closing_balance = (
                record.entitlement_days
                + record.carry_forward_days
                + record.negative_adjustment_days
                - record.approved_leave_days
            )

        return True

    @api.model
    def cron_create_annual_cycles(self):

        today = fields.Date.context_today(self)
        year = today.year

        configs = self.env["annual.leave.config"].sudo().search([
            ("active", "=", True),
        ])

        for config in configs:

            employees = self.env["hr.employee"].sudo().search([
                ("company_id", "=", config.company_id.id),
                ("active", "=", True),
            ])

            for employee in employees:

                joining_date = (
                    employee.first_contract_date
                    if "first_contract_date" in employee._fields
                    else False
                )

                if not joining_date and employee.version_id:
                    joining_date = (
                        employee.version_id.contract_date_start
                    )

                if not joining_date:
                    continue

                joining_date = fields.Date.to_date(joining_date)

                start = max(
                    date(year, 1, 1),
                    joining_date,
                )

                end = date(year, 12, 31)

                if start > end:
                    continue

                existing = self.search_count([
                    ("employee_id", "=", employee.id),
                    ("leave_type_id", "=", config.leave_type_id.id),
                    ("year", "=", year),
                ])

                if existing:
                    continue

                cycle = self.create({
                    "employee_id": employee.id,
                    "company_id": config.company_id.id,
                    "config_id": config.id,
                    "leave_type_id": config.leave_type_id.id,
                    "year": year,
                    "period_start": start,
                    "period_end": end,
                })

                cycle.action_process()

        return True