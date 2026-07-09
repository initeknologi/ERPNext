# Data Model — Storage Onboarding

Design notes for the CryoCord CRM assessment. This documents *why* the model is shaped this way.

## ERPNext Reuse

| Record | Decision | Rationale |
|---|---|---|
| **Customer** | Reused (Link) | Standard ERPNext master — avoids duplicate client records and keeps CRM/finance alignment |
| **Lead** | Reused (optional Link) | Preserves CRM handover traceability without creating a parallel lead master |
| **Opportunity** | Reused (optional Link) | Same as Lead — optional context for sales pipeline continuity |
| **Company / Currency** | Reused | Required for ERPNext financial consistency |

We deliberately **did not** create a custom Client or Customer master.

## Parent DocType: Storage Onboarding

Represents one onboarding case from sales request through operations approval.

| Field group | Key fields | Notes |
|---|---|---|
| Identity | `naming_series` → `SOB-.YYYY.-` | Auditable, sequential case IDs |
| Customer | `customer`, `customer_name` (fetched) | Single source of truth from ERPNext |
| Ownership | `sales_officer` | Used later for separation-of-duties checks |
| Line items | `requested_packages` (Table) | Child table — see below |
| Financials | `currency`, `total_amount` (computed) | Server-side totals, not UI-only |
| Workflow | `workflow_state`, approval metadata | Custom state machine (not submit/cancel) |

### Why a custom parent DocType?

Standard ERPNext **Quotation** / **Sales Order** do not model CryoCord's internal approval lifecycle (operations review of storage packages + discounts before agreement). A dedicated case record keeps the workflow auditable without overloading transactional documents.

## Child Table vs Separate DocType

| Approach | Used for | Why |
|---|---|---|
| **Child table** (`Requested Package`) | Package lines on one case | Lines have no independent lifecycle; always edited in context of one onboarding case |
| **Separate DocType** (future: Audit Log) | Append-only transition history | Needs its own records, queried independently, never edited in-place |

Child table rows inherit parent permissions and are not independently named — per [Frappe child DocType conventions](https://docs.frappe.io/framework/user/en/basics/doctypes/child-doctype).

## Child Table: Requested Package

| Field | Type | Purpose |
|---|---|---|
| `package_name` | Data | Human-readable package label |
| `storage_service_type` | Select | Cord Blood, Cord Tissue, etc. — domain-specific |
| `quantity` | Int | Units requested |
| `rate` | Currency | Base price |
| `discount_percentage` | Percent | Sales discount — validated 0–100 |
| `net_rate` | Currency (computed) | Rate after discount |
| `amount` | Currency (computed) | `net_rate × quantity` |

Amounts are computed in **Python** (`validate`) and mirrored in **JS** for responsive UI — server values always win on save.

## Server-Side Guards (implemented in this PR)

- Invalid workflow transitions blocked via `ALLOWED_TRANSITIONS`
- At least one package required before `Pending Approval` and beyond
- No negative rates, quantities, or amounts
- Rejection requires `rejection_reason`
- Approved/Closed cases: immutable customer, packages, and financial fields
- Approval metadata stamped (`approved_by`, `approved_on`, `submitted_for_approval_on`)

## Next Steps

- [x] Workflow state machine with controlled transition API
- [x] Separation of duties (creator cannot approve/reject)
- [x] DocPerm + `has_permission` for Sales Officer / Operations Manager
- [x] Append-only audit log DocType
