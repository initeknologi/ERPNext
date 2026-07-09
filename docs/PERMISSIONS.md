# Role & Permission Matrix

Required assessment documentation for Storage Onboarding access control.

Extended design rationale: [`DESIGN_RATIONALE.md`](DESIGN_RATIONALE.md)

## Design Principles

1. **DocPerm (Role Permissions)** — baseline create/read/write flags per Frappe role
2. **`has_permission` hook** — state-aware and ownership-aware overrides in Python
3. **`permission_query_conditions`** — list-view filtering for Sales Officers
4. **Workflow guards** — action-level role checks + separation of duties

UI hiding alone is **not** sufficient. All rules below are enforced server-side.

## Role & Permission Matrix

| Business role | Frappe role | Create | Read | Edit draft (own) | Edit draft (others) | Submit | Approve | Reject | Reopen | Mark ready | Close | Delete | Enforcement |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|---|
| Sales Officer | Sales Officer | ✓ | own | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✓ | ✗ | draft own | DocPerm + Python |
| Operations Manager | Operations Manager | ✗ | all | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ | DocPerm + Python |
| System / support | System Manager | ✓ | all | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | DocPerm |
| **Separation rule** | — | — | — | — | — | — | **✗ if creator** | **✗ if creator** | — | — | — | — | **Python** |

## Workflow Transition Matrix

| Transition | From state | To state | Allowed roles | Separation of duties | Enforcement |
|---|---|---|---|---|---|
| Submit for approval | Draft | Pending Approval | Sales Officer | — | Python workflow + write perm |
| Approve | Pending Approval | Approved | Operations Manager | Creator cannot approve own case | Python workflow + write perm |
| Reject | Pending Approval | Rejected | Operations Manager | Creator cannot reject own case | Python workflow + write perm |
| Reopen | Rejected | Draft | Sales Officer (own case) | — | Python workflow + write perm |
| Mark ready | Approved | Ready | Sales Officer, Operations Manager | — | Python workflow + write perm |
| Close | Ready | Closed | Operations Manager | — | Python workflow + write perm |

## Implementation Map

| Rule | File | Function |
|---|---|---|
| Baseline DocPerm | `storage_onboarding.json` | `permissions[]` |
| Read/write/delete overrides | `utils/permissions.py` | `has_storage_onboarding_permission()` |
| List view filter (Sales → own) | `utils/permissions.py` | `get_storage_onboarding_permission_query_conditions()` |
| Hook registration | `hooks.py` | `has_permission`, `permission_query_conditions` |
| Creator ≠ approver | `utils/workflow.py` | `validate_separation_of_duties()` |
| Creator blocked while pending | `utils/permissions.py` | `can_write()` |
| Action-level role check | `utils/workflow.py` | `validate_action_permission()` |

## Why DocPerm alone is not enough

Frappe Role Permissions cannot express:

- "Write only when `workflow_state = Draft` and `sales_officer = current user`"
- "Creator cannot approve their own case even if they hold Operations Manager role"
- "Operations Manager cannot create new onboarding cases"

These rules are implemented in `utils/permissions.py` and `utils/workflow.py`.

## Assigning Roles to Users

After install, assign roles via **User > Roles**:

```
Sales user     → Sales Officer
Operations user → Operations Manager
```

Or via bench console:

```python
user = frappe.get_doc("User", "sales@example.com")
user.append("roles", {"role": "Sales Officer"})
user.save()
```

## Test Checklist

- [ ] Sales Officer creates a Draft case assigned to themselves
- [ ] Sales Officer cannot see other officers' cases in list view
- [ ] Operations Manager sees all cases including Pending Approval
- [ ] Sales Officer submits own case for approval
- [ ] Same Sales Officer **cannot** approve their own case (even with Ops role)
- [ ] Different Operations Manager can approve/reject
- [ ] Sales Officer can reopen rejected own case to Draft
- [ ] Direct API POST changing `workflow_state` is blocked
