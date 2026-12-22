# Annual Leave Negative Cap - Multi-Company Fix (Odoo 19)

## Purpose

This addon addresses a possible multi-company context mismatch during
Odoo Time Off allocation validation.

It is designed for a shared Annual Leave time-off type used by multiple
companies. Before Odoo performs its normal validity check, the addon
adds the company of each employee on the leave request to the
`allowed_company_ids` context.

## What it does not do

- It does not create or approve allocations.
- It does not bypass the requirement for a valid allocation.
- It does not disable the configured maximum negative balance.
- It does not change leave approval or refusal workflows.
- It does not change other time-off types' negative-cap settings.

## Installation

1. Back up the database and test on a staging branch first.
2. Copy `annual_leave_negative_cap_fix` into your custom addons directory.
3. Push the change to your Odoo.sh staging branch.
4. Update the Apps list if required.
5. Install **Annual Leave Negative Cap - Multi-Company Fix**.
6. Restart/update the module if you later change its Python code.

## Configuration

On the shared Annual Leave type:
- Requires Allocation: enabled
- Allow Negative Cap: enabled
- Maximum Excess Amount: set to your approved company policy limit

The employee must still have an approved Regular Allocation whose
validity covers the requested leave dates.

## Test plan

Test separately with Company A and Company B:

1. Employee has an approved allocation and zero remaining balance.
2. Request leave within the configured maximum negative amount.
   Expected: standard Odoo validation accepts the request.
3. Request leave that would exceed the configured maximum negative amount.
   Expected: Odoo rejects the request.
4. Test an employee with no approved allocation.
   Expected: Odoo rejects the request.
5. Test a non-Annual-Leave type.
   Expected: unchanged standard Odoo behavior.

## Important diagnostic note

This addon addresses the multi-company context path only. If the error
remains after installation, the allocation lookup is failing for another
reason (for example, allocation dates, employee/type mismatch, or the
allocation's company). Do not increase the cap or bypass validation to
hide that underlying data issue.

Validate the addon against your exact Odoo.sh 19 build on staging before
deploying to production.
