# Product Cost Price History — Odoo 19

Automatically records changes to product cost (`standard_price`) with the previous value, new value, difference, product/variant, active company, user, and timestamp.

## Coverage

- Product template cost edits (Odoo's template inverse writes the variant cost).
- Product variant cost edits.
- Imports and other server-side ORM writes that update `standard_price`.
- Company-dependent cost values: the log stores the company active for the write and that company's currency.

Tracking is implemented on `product.product.write()`. This is intentional: in Odoo 19, `product.template.standard_price` is computed/inversed through the product variants. Tracking at the variant write layer avoids duplicate records when a template edit is propagated to a variant.

## Installation

1. Download and extract `product_cost_price_history.zip`.
2. Copy the `product_cost_price_history` folder into your Odoo.sh custom addons Git repository.
3. Commit and push the module to the required Odoo.sh branch.
4. In Odoo, enable Developer Mode if needed, open Apps, update the Apps list, and search for **Product Cost Price History**.
5. Install the module.
6. Open Inventory → Cost Price History. A **Cost History** smart button is also available on the product template form after at least one cost change has been recorded.

## Access and audit behaviour

- All internal users have read-only access to history records.
- History rows are created automatically with elevated permissions by the tracking code.
- Normal users cannot create, edit, or delete history rows through the UI or ORM access rights. The model also rejects direct write/unlink calls.
- There is no company record rule, so internal users can read the full history across companies, as requested.

## Important notes

- The tracked company is `env.company` at the time of the cost write. This is the company context used by Odoo for the company-dependent cost value.
- Only changes that pass through the Odoo ORM `write()` method are tracked. Direct SQL updates bypass ORM hooks and cannot be logged by this module.
- Cost changes made by automated valuation/AVCO recomputations are also recorded if they write `standard_price`. If you only want manual edits and imports, the tracking logic should be narrowed after testing your valuation workflows.
- Test first on a staging branch with representative single-company and multi-company products, including products with multiple variants.

## Technical files

- `models/product_product.py`: captures old/new cost around `standard_price` writes.
- `models/product_cost_price_history.py`: immutable audit model.
- `models/product_template.py`: history count and smart-button action.
- `views/`: history list/form/search/menu and product smart button.
- `security/ir.model.access.csv`: read-only access for internal users.


## Product chatter logging

Every effective `standard_price` change creates the audit history record and an internal note in the related product template chatter. For variant cost changes, the note is posted on the shared product template and identifies the specific variant and internal reference. The note includes the old cost, new cost, difference, company, user, and timestamp.
