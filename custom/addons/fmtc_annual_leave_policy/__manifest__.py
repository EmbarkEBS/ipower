{
    "name": "FMTC Annual Leave & Payroll Policy",
    "version": "19.0.1.0.2",
    "category": "Human Resources/Time Off",
    "summary": "Calendar-day annual leave policy with carryover expiry and next-year borrowing",
    "description": """
Implements the FMTC Annual Leave policy for Odoo 19:
- Calendar-day duration calculation (sandwich rule) aligned to employee schedule/timezone.
- Pro-rated annual leave allocations (default 30 days/year) scoped by company.
- Carryover expiry tracking across grant years.
- Next-year leave borrowing up to a configurable cap.
- Bypasses Odoo native _check_validity allocation block strictly for valid borrow scenarios.
- Tracks borrowed_days on hr.leave, borrowed_from_next_year and net_remaining_days on hr.leave.allocation.
    """,
    "author": "FMTC",
    "license": "LGPL-3",
    "depends": [
        "hr_holidays",
    ],
    "data": [
        "data/ir_cron.xml",
        "views/hr_leave_type_views.xml",
        "views/hr_leave_views.xml",
        "views/hr_leave_allocation_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
