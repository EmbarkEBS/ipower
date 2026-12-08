# Supplier Default Taxes — Odoo 19

## Features
- Company-specific Sales and Purchase tax defaults per commercial supplier.
- Supplier defaults replace product taxes when configured.
- Product/account taxes remain in effect when the relevant supplier default is empty.
- Fiscal position mapping is applied to configured taxes.
- Works on Sales Orders, Purchase Orders, Customer Invoices and Vendor Bills.
- Draft invoice lines are refreshed when the invoice partner, company or fiscal position changes.
- Existing posted entries are not rewritten by the module's partner onchange/write logic.

## Installation
1. Copy `supplier_default_taxes` into your Odoo custom addons directory.
2. Restart the Odoo service.
3. Update the Apps list.
4. Install **Supplier Default Taxes**.
5. Open a supplier company contact and configure the **Default Taxes** tab for each company.

## Important deployment notes
- Test first on a staging database.
- The module applies to records whose partner's commercial entity has a company-specific configuration.
- Taxes shared across companies (`company_id` unset) are accepted; company-specific taxes must match the configured company.
- Existing confirmed orders are not automatically mass-updated. Change/reselect the product or explicitly refresh line taxes if required.
- Odoo's standard fiscal-position tax mapping remains in place.
