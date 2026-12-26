from odoo import api, fields, models

LEAVE_REQUEST_TYPE_ID = 75
ALLOWED_EMPLOYEE_TYPE_IDS = [75, 76, 77, 78]


class HrLeave(models.Model):
    _inherit = "hr.leave"

    requested_as_leave_request = fields.Boolean(
        string="Submitted as Leave Request",
        copy=False,
        readonly=True,
    )
    is_time_off_officer = fields.Boolean(
        string="Is Time Off Officer",
        compute="_compute_is_time_off_officer",
    )
    allowed_holiday_status_ids = fields.Many2many(
        comodel_name="hr.leave.type",
        string="Allowed Time Off Types",
        compute="_compute_allowed_holiday_status_ids",
    )
    employee_display_type_id = fields.Many2one(
        comodel_name="hr.leave.type",
        string="Time Off Type",
        compute="_compute_employee_display_type_id",
        store=True,
        readonly=True,
    )

    def _is_time_off_officer(self):
        return (
            self.env.user.has_group("hr_holidays.group_hr_holidays_user")
            or self.env.user.has_group("hr_holidays.group_hr_holidays_manager")
        )

    @api.depends_context("uid")
    def _compute_is_time_off_officer(self):
        is_officer = self._is_time_off_officer()
        for leave in self:
            leave.is_time_off_officer = is_officer

    @api.depends("employee_id", "company_id", "holiday_status_id")
    @api.depends_context("uid", "allowed_company_ids")
    def _compute_allowed_holiday_status_ids(self):
        leave_type_model = self.env["hr.leave.type"]
        is_officer = self._is_time_off_officer()
        allowed_company_ids = self.env.context.get("allowed_company_ids") or self.env.companies.ids

        for leave in self:
            if is_officer:
                leave.allowed_holiday_status_ids = leave_type_model.search([])
                continue

            company_ids = allowed_company_ids
            if leave.company_id:
                company_ids = [leave.company_id.id]

            domain = [
                ("id", "in", ALLOWED_EMPLOYEE_TYPE_IDS),
                "|",
                ("company_id", "=", False),
                ("company_id", "in", company_ids),
            ]
            # Use sudo() only to check existence across rules, then intersect with readable records
            candidate_ids = leave_type_model.sudo().search(domain).ids
            leave.allowed_holiday_status_ids = leave_type_model.browse(candidate_ids).exists()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("holiday_status_id") == LEAVE_REQUEST_TYPE_ID:
                vals["requested_as_leave_request"] = True
        return super().create(vals_list)

    @api.depends("holiday_status_id", "requested_as_leave_request")
    def _compute_employee_display_type_id(self):
        for leave in self:
            if leave.requested_as_leave_request:
                leave.employee_display_type_id = LEAVE_REQUEST_TYPE_ID
            else:
                leave.employee_display_type_id = leave.holiday_status_id

    def _compute_display_name(self):
        super()._compute_display_name()
        if self._is_time_off_officer() or self.env.su:
            return
        for leave in self:
            if leave.requested_as_leave_request and leave.display_name:
                actual_name = leave.holiday_status_id.name or ""
                if actual_name and actual_name in leave.display_name:
                    leave.display_name = leave.display_name.replace(
                        actual_name, "Leave Request", 1
                    )