{
    'name': 'Employee Allowances & Payslip Integration (Oman / FMTC Only)',
    'version': '19.0.1.3.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Employee allowance & deduction fields (including Site Allowance) restricted to FMTC / Oman company only',
    'description': '''
Adds Housing Allowance, Travel Allowance, Food Allowance, Site Allowance, Other Allowance,
Additional Allowance, and Other Deduction (with reason/description) fields under
Wage on the Employee/Version form, visible and applied ONLY for the Oman company
(FMTC / country code OM), so UAE companies are unaffected.
''',
    'depends': [
        'hr',
        'hr_payroll',
    ],
    'data': [
        'views/hr_employee_views.xml',
        'data/hr_salary_rule_data.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
