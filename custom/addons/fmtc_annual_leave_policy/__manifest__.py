{
    "name": "FMTC Annual Leave & Payroll Policy",
    "version": "19.0.10.0.0",
    "category": "Human Resources/Time Off",
    "summary": "Per-employee joining-date annual leave allocations (30 days/yr, 30/365 mid-year pro-rata, 1-yr carryforward & 2nd/3rd-yr expiry), dynamic full-day schedule timestamps & sandwich rule, FIFO balance deduction, overlap/balance validation, and payslip loan skip",
    "depends": ["hr_holidays", "hr_work_entry_holidays", "hr_payroll"],
    "data": [
        "views/hr_leave_type_views.xml",
        "views/hr_payslip_views.xml",
        "data/ir_cron_data.xml",
    ],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}
