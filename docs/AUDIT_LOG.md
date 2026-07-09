# Append-Only Audit Log

CryoCord assessment requires an explicit audit trail beyond Frappe's built-in document versioning.

## Design

| Decision | Choice | Rationale |
|---|---|---|
| Storage | Separate DocType `Onboarding Audit Log` | Independent querying, append-only enforcement, not embedded in parent |
| vs child table | Separate linked DocType | Audit entries have their own lifecycle and must never be edited in-place |
| vs `track_changes` | Custom audit log | Versioning does not capture workflow actions, reasons, or structured transitions |
| Naming | `autoname: hash` | Unpredictable IDs reduce sequential tampering guessability |
| Creation | Server-side only | `frappe.flags.allow_audit_log_insert` + `insert(ignore_permissions=True)` |

## Recorded Fields

| Field | Source |
|---|---|
| `storage_onboarding` | Link to parent case |
| `action` | Workflow action (`create`, `submit_for_approval`, `approve`, etc.) |
| `from_state` | Previous workflow state |
| `to_state` | New workflow state |
| `reason` | Rejection reason (when applicable) |
| `performed_by` | `frappe.session.user` at time of action |
| `performed_on` | Server timestamp (`now_datetime()`) |

## When Entries Are Created

| Event | Trigger | Action value |
|---|---|---|
| Case created | `StorageOnboarding.after_insert` | `create` |
| Workflow transition | `apply_workflow_action()` after successful save | action name |

## Append-Only Enforcement

| Layer | Mechanism |
|---|---|
| DocPerm | `create: 0`, `write: 0`, `delete: 0` for all business roles |
| Controller | `validate()` throws on update; `on_trash()` throws on delete |
| `has_permission` | Blocks create/write/delete unless `allow_audit_log_insert` flag is set |
| DocType | `read_only: 1`, `track_changes: 0` |

## Read Permissions

| Role | Scope |
|---|---|
| Sales Officer | Audit entries for own cases only |
| Operations Manager | All audit entries |
| System Manager | All audit entries |

Enforced via `has_permission` + `permission_query_conditions` on `Onboarding Audit Log`.

## API

```bash
POST /api/method/cryocord_crm.api.onboarding.get_storage_onboarding_status
{ "name": "SOB-2026-00001" }
```

Returns `workflow_state` and ordered `audit_history`.

## What This Design Guarantees

- Every workflow transition performed through `apply_workflow_action()` produces exactly one audit row **after** a successful save.
- Audit rows cannot be edited or deleted through the Frappe API/UI by business users.
- Each entry records who performed the action, when, from/to states, and reason (for rejections).
- Read access respects the same ownership rules as Storage Onboarding cases.

## What This Design Does NOT Guarantee

- **Database administrator tampering**: A MariaDB DBA with direct SQL access could insert, update, or delete rows. Mitigation in production: restricted DB access, binlog monitoring, read-only replicas for reporting.
- **Administrator bypass**: Frappe `Administrator` can bypass permission hooks. Mitigation: separate audit service, immutable external log store (e.g. WORM storage, SIEM).
- **Pre-audit failures**: If `doc.save()` fails, no audit entry is written (by design — no transition occurred).
- **Non-workflow edits**: Field changes in Draft/Rejected are not logged in this audit table (only state transitions). Use `track_changes` on Storage Onboarding for field-level history if needed.
- **Clock accuracy**: Timestamps use server time; NTP drift across nodes is not handled.

## Production Hardening (with more time)

1. Write-ahead log to external immutable store (S3 Object Lock, Azure Immutable Blob)
2. Database triggers blocking UPDATE/DELETE on `tabOnboarding Audit Log`
3. Signed hash chain linking consecutive audit entries per case
4. Async audit write with retry queue to survive transient DB errors

## Test Checklist

- [ ] Create case → audit row with action `create`
- [ ] Submit for approval → audit row with from/to states
- [ ] Reject with reason → reason stored in audit row
- [ ] Attempt to edit audit log via UI → blocked
- [ ] Attempt to delete audit log → blocked
- [ ] Sales Officer cannot read other officers' audit entries
- [ ] `get_onboarding_status` returns ordered history
