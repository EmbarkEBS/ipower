{
    "name": "Time Off Negative Cap Validation Fix",
    "version": "19.0.1.0.0",
    "category": "Human Resources/Time Off",
    "summary": "Fix negative leave balance validation",
    "description": """
        Fixes negative leave balance validation for Odoo 19.

        Features:
        - Supports required leave allocations.
        - Supports Allow Negative Cap.
        - Respects maximum negative balance.
        - Correctly handles editing existing leave requests.
        - Supports multiple companies.
        - Preserves standard validation for other leave types.
    """,
    "author": "Embark Interactive Private Limited",
    "license": "LGPL-3",
    "depends": [
        "hr_holidays",
    ],
    "data": [],
    "installable": True,
    "application": False,
}