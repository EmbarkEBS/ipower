# Product Multi-Company Assignment — Odoo 19

## What it does
- Adds `company_ids` (Many2many to `res.company`) on `product.template`.
- Shows the field on the Product Template form as tags.
- Restricts product-template and product-variant visibility to assigned companies.
- Defaults new products to the companies currently enabled for the user.
- Keeps the standard `company_id` field in the database/model for compatibility.

## Important design note — please read before production installation
Odoo's standard product security and several product computations are based on the
single-company `company_id` field. This module clears `company_id` on product
creation and whenever `company_ids` is changed, so the standard company-based
product rules treat the record as shared. The new global rules then apply the
Many2many assignment as the visibility boundary.

This can affect company-specific product behavior, notably cost currency and
other computations that use `product.template.company_id`. If your companies
use different currencies or rely on company-specific product costs, this design
must be extended with company-dependent fields and tested against your installed
apps before production use.

## Existing products
The module does not automatically rewrite existing products during installation.
Before enabling the new rules, populate `company_ids` for existing products.
For a one-company legacy product, assign its current `company_id` to `company_ids`.
For a shared product, assign every intended company.

Because the rules are global, products with an empty `company_ids` will not be
visible to ordinary users after installation. Plan and test the data update in
a staging database first.

## Installation
1. Copy `product_multi_company_assignment` into your Odoo.sh custom addons path.
2. Push the branch and wait for the build.
3. Update the Apps list.
4. Install **Product Multi-Company Assignment**.
5. On staging, assign companies to all existing products before testing user access.
6. Test product search, quotations, purchase orders, receipts, deliveries, inventory
   adjustments, manufacturing, barcode flows, imports, and scheduled jobs.

## Security behavior
A product assigned to Company A and Company B is visible when either A or B is
active in the user's company selector. It is not visible to a user whose active
company set contains only Company C.

The rules restrict read/search access. Access rights for creating, editing, and
deleting products continue to come from Odoo's standard product groups.
