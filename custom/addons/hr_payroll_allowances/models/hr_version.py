from odoo import api, fields, models


ALLOWANCE_FIELD_MAP = [
    ('housing_allowance', 'Housing Allowance', 'HRA', 11, 'ALW', False),
    ('travel_allowance', 'Travel Allowance', 'TRA', 12, 'ALW', False),
    ('food_allowance', 'Food Allowance', 'FOOD', 13, 'ALW', False),
    ('site_allowance', 'Site Allowance', 'SITE_ALW', 14, 'ALW', False),
    ('other_allowance', 'Other Allowance', 'OTH_ALW', 15, 'ALW', False),
    ('additional_allowance', 'Additional Allowance', 'ADD_ALW', 16, 'ALW', False),
    ('other_deduction', 'Other Deduction', 'OTH_DED', 60, 'DED', True),
]


class HrVersion(models.Model):
    _inherit = 'hr.version'

    is_fmtc_oman_company = fields.Boolean(
        string='Is FMTC / Oman Company',
        compute='_compute_is_fmtc_oman_company',
        store=False,
    )
    housing_allowance = fields.Monetary(
        string='Housing Allowance',
        currency_field='currency_id',
        tracking=True,
    )
    travel_allowance = fields.Monetary(
        string='Travel Allowance',
        currency_field='currency_id',
        tracking=True,
    )
    food_allowance = fields.Monetary(
        string='Food Allowance',
        currency_field='currency_id',
        tracking=True,
    )
    site_allowance = fields.Monetary(
        string='Site Allowance',
        currency_field='currency_id',
        tracking=True,
    )
    other_allowance = fields.Monetary(
        string='Other Allowance',
        currency_field='currency_id',
        tracking=True,
    )
    additional_allowance = fields.Monetary(
        string='Additional Allowance',
        currency_field='currency_id',
        tracking=True,
    )
    other_deduction = fields.Monetary(
        string='Other Deduction',
        currency_field='currency_id',
        tracking=True,
        help='Amount deducted from allowances/pay on the payslip.',
    )
    other_deduction_reason = fields.Char(
        string='Other Deduction Reason',
        tracking=True,
        help='Reason or description explaining why Other Deduction is being deducted.',
    )
    total_allowances = fields.Monetary(
        string='Total Net Allowances',
        currency_field='currency_id',
        compute='_compute_total_allowances',
        store=True,
    )
    total_package = fields.Monetary(
        string='Total Package (Wage + Allowances)',
        currency_field='currency_id',
        compute='_compute_total_allowances',
        store=True,
    )

    @api.depends('company_id', 'company_id.country_id', 'company_id.country_code', 'company_id.name')
    def _compute_is_fmtc_oman_company(self):
        for rec in self:
            company = rec.company_id or self.env.company
            country_code = (company.country_code or company.country_id.code or '').upper()
            name = (company.name or '').upper()
            rec.is_fmtc_oman_company = (
                country_code == 'OM'
                or 'FMTC' in name
                or 'FAHAD MAQBOOL' in name
            )

    @api.depends(
        'wage',
        'housing_allowance',
        'travel_allowance',
        'food_allowance',
        'site_allowance',
        'other_allowance',
        'additional_allowance',
        'other_deduction',
    )
    def _compute_total_allowances(self):
        for rec in self:
            net_allowances = (
                (rec.housing_allowance or 0.0)
                + (rec.travel_allowance or 0.0)
                + (rec.food_allowance or 0.0)
                + (rec.site_allowance or 0.0)
                + (rec.other_allowance or 0.0)
                + (rec.additional_allowance or 0.0)
                - (rec.other_deduction or 0.0)
            )
            rec.total_allowances = net_allowances
            rec.total_package = (rec.wage or 0.0) + net_allowances

    def write(self, vals):
        res = super().write(vals)
        watched_fields = {f[0] for f in ALLOWANCE_FIELD_MAP}
        if watched_fields.intersection(vals.keys()):
            self._sync_open_payslips()
        return res

    def _sync_open_payslips(self):
        Payslip = self.env['hr.payslip']
        for version in self:
            if not version.is_fmtc_oman_company:
                continue
            domain = [('state', 'in', ('draft', 'verify'))]
            if version.employee_id:
                domain.append(('employee_id', '=', version.employee_id.id))
            slips = Payslip.search(domain)
            matching_slips = slips.filtered(
                lambda s: (s.version_id and s.version_id.id == version.id)
                or (not s.version_id and s.employee_id.version_id.id == version.id)
            )
            if matching_slips:
                matching_slips.compute_sheet()
