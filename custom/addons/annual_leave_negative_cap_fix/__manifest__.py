{
    "name": "Annual Leave Negative Cap - Multi-Company Fix",
    "version": "19.0.1.0.0",
    "category": "Human Resources/Time Off",
    "summary": "Preserve Odoo negative-cap validation while including the employee company context",
    "description": """
Corrects a multi-company context issue during time-off allocation validation.
It adds the companies of the employees on the leave request to the allowed
company context before delegating to Odoo's standard validity check.

Odoo's standard allocation existence checks, negative balance limit,
approval workflow, and other leave validations remain in place.
""",
    "author": "Embark Interactive Private Limited",
    "license": "LGPL-3",
    "depends": ["hr_holidays"],
    "data": [],
    "installable": True,
    "application": False,
}
