# Historical Data – Odoo 19

## Purpose
Standalone historical vendor bill register. It does not create `account.move`
records, journal entries, payments, or modify standard Accounting workflows.

## Installation
1. Copy the `historical_data` folder into your custom addons repository.
2. Commit and push the module to your Odoo.sh branch.
3. Update the Apps list if needed.
4. Install **Historical Data** from Apps.

## Access
All internal users (`base.group_user`) receive create, read, write, and delete
permissions for historical bills and their invoice lines.

## Calculations
- Item Amount = Quantity × Price
- Subtotal = Sum of Item Amounts
- Tax Total = Sum of manually entered Tax Amounts
- Total Amount = Subtotal + Tax Total

## Notes
- Reference is the vendor invoice number.
- Vendor, payment term, PO number, currency, account and tax description are
  manually entered text values.
- Bill Date and Due Date are date fields.
- Exchange Rate, quantity, price and tax amount are numeric fields.
- Status values: Draft, Posted, Paid, Partially Paid, Overdue, Cancelled.
