{
    "name": "Annual Leave Management",
    "version": "19.0.1.0.0",
    "category": "Human Resources/Time Off",
    "summary": "Automated annual leave allocation and carry forward",
    "author": "Embark Interactive Private Limited",
    "license": "LGPL-3",
    "depends": [
        "hr",
        "hr_holidays",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_cron.xml",
        "views/annual_leave_config_views.xml",
        "views/annual_leave_cycle_views.xml",
        "views/annual_leave_settlement_views.xml",
        "views/hr_employee_views.xml",
        "views/menu.xml",
    ],
    "installable": True,
    "application": True,
}