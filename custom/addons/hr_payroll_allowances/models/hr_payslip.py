import calendar

from odoo import api, models

from .hr_version import ALLOWANCE_FIELD_MAP

PRORATED_FIELDS = {'housing_allowance', 'travel_allowance'}


def _prorate_amount_for_slip(slip, field_name):
    src = slip.version_id or slip.employee_id.version_id or slip.employee_id
    amount = (getattr(src, field_name, 0.0) or 0.0) if src else 0.0
    if not amount or not slip.date_from or not slip.date_to:
        return 0.0

    period_start = slip.date_from
    period_end = slip.date_to
    days_in_month = calendar.monthrange(period_start.year, period_start.month)[1]

    version = slip.version_id or slip.employee_id.version_id
    join_date = version.date_start if version and version.date_start else None
    if not join_date and slip.employee_id and slip.employee_id.create_date:
        join_date = slip.employee_id.create_date.date()

    start_date = max(period_start, join_date) if join_date else period_start
    if start_date > period_end:
        return 0.0

    active_days = (period_end - start_date).days + 1
    return round(amount * (active_days / days_in_month), 3)


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    def _is_fmtc_oman_slip(self):
        self.ensure_one()
        company = self.company_id or self.employee_id.company_id or self.env.company
        country_code = (company.country_code or company.country_id.code or '').upper()
        name = (company.name or '').upper()
        return (
            country_code == 'OM'
            or 'FMTC' in name
            or 'FAHAD MAQBOOL' in name
        )

    def get_prorated_allowance(self, field_name):
        self.ensure_one()
        return _prorate_amount_for_slip(self, field_name)

    @api.model_create_multi
    def create(self, vals_list):
        payslips = super().create(vals_list)
        payslips._ensure_allowance_rules_on_structure()
        return payslips

    def _ensure_allowance_rules_on_structure(self):
        Rule = self.env['hr.salary.rule']
        Category = self.env['hr.salary.rule.category']
        alw_cat = Category.search([('code', '=', 'ALW')], limit=1)
        ded_cat = Category.search([('code', '=', 'DED')], limit=1)

        for slip in self:
            if not slip._is_fmtc_oman_slip():
                continue
            struct = slip.struct_id
            if not struct:
                continue
            for field_name, label, code, seq, cat_code, is_ded in ALLOWANCE_FIELD_MAP:
                existing = Rule.search([
                    ('struct_id', '=', struct.id),
                    ('code', '=', code),
                ], limit=1)
                if existing:
                    continue
                cat = ded_cat if is_ded else alw_cat
                if not cat:
                    continue
                if is_ded:
                    expr = (
                        "src = payslip.version_id or employee.version_id or employee\n"
                        f"result = -(src.{field_name} or 0.0)"
                    )
                elif field_name in PRORATED_FIELDS:
                    expr = f"result = payslip.get_prorated_allowance('{field_name}')"
                else:
                    expr = (
                        "src = payslip.version_id or employee.version_id or employee\n"
                        f"result = src.{field_name} or 0.0"
                    )
                Rule.create({
                    'name': label,
                    'code': code,
                    'sequence': seq,
                    'category_id': cat.id,
                    'struct_id': struct.id,
                    'appears_on_payslip': True,
                    'condition_select': 'python',
                    'condition_python': (
                        "src = payslip.version_id or employee.version_id or employee\n"
                        f"result = bool(src.{field_name})"
                    ),
                    'amount_select': 'code',
                    'amount_python_compute': expr,
                })

    def compute_sheet(self):
        self._ensure_allowance_rules_on_structure()
        res = super().compute_sheet()
        self._apply_other_deduction_description()
        return res

    def _apply_other_deduction_description(self):
        for slip in self:
            if not slip._is_fmtc_oman_slip():
                continue
            src = slip.version_id or slip.employee_id.version_id or slip.employee_id
            reason = (src.other_deduction_reason or '').strip() if src else ''
            ded_amount = (src.other_deduction or 0.0) if src else 0.0
            if not reason or not ded_amount:
                continue
            for line in slip.line_ids.filtered(lambda l: l.code == 'OTH_DED'):
                if 'name' in line._fields:
                    line.name = f"Other Deduction ({reason})"