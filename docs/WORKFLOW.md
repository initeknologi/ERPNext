# Workflow State Machine — Storage Onboarding

## Why not Frappe Workflow alone?

Frappe Workflow can drive UI transitions, but the assessment requires:

1. **API-safe guards** — someone can POST state changes directly via REST
2. **Separation of duties** — creator cannot approve their own case
3. **Business rules on transition** — packages required, rejection reason, immutability

Server-side Python remains the source of truth. UI buttons are a convenience layer.

## State Diagram

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> PendingApproval: submit_for_approval
    PendingApproval --> Approved: approve
    PendingApproval --> Rejected: reject
    Rejected --> Draft: reopen
    Approved --> Ready: mark_ready
    Ready --> Closed: close
    Closed --> [*]
```

## Actions & Guards

| Action | From → To | Allowed roles | Extra guards |
|---|---|---|---|
| `submit_for_approval` | Draft → Pending Approval | Sales Officer | ≥1 package line |
| `approve` | Pending Approval → Approved | Operations Manager | total > 0; **not creator** |
| `reject` | Pending Approval → Rejected | Operations Manager | reason required; **not creator** |
| `reopen` | Rejected → Draft | Sales Officer | — |
| `mark_ready` | Approved → Ready | Sales Officer, Operations Manager | — |
| `close` | Ready → Closed | Operations Manager | — |

`System Manager` may perform any action (for development/support).

## Enforcement Layers

| Layer | What it blocks |
|---|---|
| **Python `validate()`** | Direct `workflow_state` edits, invalid transitions, locked field changes |
| **`apply_workflow_action()`** | Role checks + separation of duties before save |
| **Whitelisted API** | `cryocord_crm.api.onboarding.*` — same guards, callable via REST |
| **Client JS** | Hides edit on locked fields; shows only permitted action buttons |

## Separation of Duties

```python
# cryocord_crm/utils/workflow.py
if doc.sales_officer == user and action in (APPROVE, REJECT):
    frappe.throw("You cannot approve or reject a case you created.")
```

This is enforced in Python, not by hiding the Approve button.

## API Usage

```bash
# Get allowed actions for current user
GET /api/method/cryocord_crm.api.onboarding.get_workflow_actions?name=SOB-2026-00001

# Submit for approval
POST /api/method/cryocord_crm.api.onboarding.submit_for_approval
{ "name": "SOB-2026-00001" }

# Reject with reason
POST /api/method/cryocord_crm.api.onboarding.reject
{ "name": "SOB-2026-00001", "reason": "Discount exceeds policy limit" }
```

All endpoints use `@frappe.whitelist()` with permission checks via `doc.check_permission()`.

## Field Locking by State

| State | Business fields editable? |
|---|---|
| Draft | Yes |
| Rejected | Yes (fix and resubmit) |
| Pending Approval | **No** — under review |
| Approved | **No** — immutable |
| Ready | **No** |
| Closed | **No** |

## Next Steps

- [ ] Append-only audit log on each transition
- [ ] DocPerm fixtures for Sales Officer / Operations Manager
- [ ] Combined status + audit REST endpoint (assessment requirement)
