# Design Rationale — CryoCord CRM Assessment

This document expands the README design rationale with file references and decision context.

## Assessment Questions Answered

### 1. Why reuse `Customer` instead of a custom client master?

CryoCord's brief requires a **system-of-record discipline** — one canonical client record across CRM, finance, and operations.

| Factor | Reusing `Customer` | Custom client DocType |
|---|---|---|
| Duplicate risk | None — same record in CRM and onboarding | Would need sync rules with ERPNext CRM |
| Finance alignment | Customer already links to invoices, payments | Would require custom integration |
| Upgrade safety | Standard DocType maintained by ERPNext | Extra maintenance surface |
| Assessment fit | Directly demonstrates ERPNext reuse judgement | Would fail the reuse criterion |

We link optionally to `Lead` and `Opportunity` for CRM handover traceability without duplicating pipeline masters.

**Files:** `storage_onboarding.json` (customer field), `hooks.py` (`required_apps = ["erpnext"]`)

---

### 2. Child table vs separate linked DocType?

| Data | Structure | Reason |
|---|---|---|
| Package lines | **Child table** (`Requested Package`) | No independent lifecycle; always belongs to one case; inherits parent permissions |
| Audit trail | **Separate DocType** (`Onboarding Audit Log`) | Append-only; queried independently; own permission rules; never edited in-place |

Child tables in Frappe are not independently named and cannot have their own permission model — appropriate for line items but wrong for audit records that must survive as immutable evidence.

**Files:** `requested_package.json` (`istable: 1`), `onboarding_audit_log.json` (standalone)

---

### 3. Why is server-side validation still necessary if Frappe Workflow exists?

Frappe Workflow drives UI transitions but does not satisfy the assessment on its own:

1. **API bypass** — users can POST `workflow_state` changes directly via REST
2. **Separation of duties** — Workflow cannot express "creator ≠ approver" without custom conditions
3. **Business rules** — "≥1 package before approval", "rejection requires reason", immutability after Approved
4. **Action-level roles** — different roles per transition (Sales submits, Ops approves)

Our approach: custom `workflow_state` field + `apply_workflow_action()` + Python `validate()` guards. UI buttons are a convenience layer; Python is the source of truth.

**Files:** `utils/workflow.py`, `storage_onboarding.py`, `api/onboarding.py`

---

### 4. How are permissions enforced beyond hiding fields or buttons?

Four server-side layers:

| Layer | Mechanism | What it prevents |
|---|---|---|
| DocPerm | `storage_onboarding.json` permissions[] | Baseline role access |
| `has_permission` | `utils/permissions.py` | State-aware read/write; ownership checks |
| `permission_query_conditions` | Same file | Sales Officer seeing others' cases in list view |
| Workflow guards | `utils/workflow.py` | Unauthorized transitions; creator approving own case |

Hiding a button in JS does not remove the API surface. Every write path goes through `check_permission("write")` and workflow validation.

**Files:** `hooks.py` (hook registration), `utils/permissions.py`

---

### 5. What does the audit trail guarantee — and what does it not?

**Guarantees:**
- One append-only row per workflow transition (after successful save)
- Records: who, when, from-state, to-state, reason
- Business users cannot edit/delete audit rows via UI or API
- Read access follows case ownership rules

**Does NOT guarantee:**
- Protection against database administrator direct SQL tampering
- Protection against Frappe `Administrator` bypassing hooks
- Logging of non-transition field edits in Draft (use `track_changes` on parent for that)
- External immutable storage (WORM/SIEM) — would be a production hardening step

**Files:** `utils/audit.py`, `onboarding_audit_log.py`, `docs/AUDIT_LOG.md`

---

### 6. How does the app stay upgrade-safe during ERPNext upgrades?

| Practice | Implementation |
|---|---|
| No core edits | All code in `cryocord_crm` custom app |
| `required_apps` | Declares ERPNext dependency in `hooks.py` |
| Version pinning | `pyproject.toml` → `frappe >=15,<16` and `erpnext >=15,<16` |
| Fixtures | Roles synced via `bench migrate` (not manual UI setup) |
| Patches | `patches.txt` for schema changes that cannot be expressed in DocType JSON |
| Hooks only | Integration via `hooks.py`, not monkey-patching ERPNext |

After pulling updates: `bench migrate` → `bench build --app cryocord_crm` → smoke test workflow transitions.

**Files:** `pyproject.toml`, `hooks.py`, `patches.txt`, `fixtures/role.json`

---

## Assumptions

1. Single company deployment (CryoCord Indonesia) — `company` field exists but multi-company rules are not customized
2. One sales officer owns each case (`sales_officer` field) — no multi-owner collaboration model
3. ERPNext v15 / Frappe v15 on MariaDB 10.6+ with standard bench setup
4. Users are assigned `Sales Officer` or `Operations Manager` roles explicitly
5. Healthcare-specific compliance (PDPA, PIC/S) is addressed at infrastructure level, not in this app layer
6. English UI labels; currency defaults from Company settings

## With More Time

1. **Frappe Workflow integration** as UI layer on top of existing Python guards (not replacing them)
2. **Database triggers** on audit table blocking UPDATE/DELETE
3. **External audit sink** (S3 Object Lock / SIEM) for regulatory environments
4. **Print format** for approved storage agreement PDF
5. **CI pipeline** with `bench run-tests` and lint checks
6. **Indonesia e-invoicing** integration once case reaches Closed
7. **Dashboard** with pending approval KPIs for management

## Production-Readiness (Extended)

See README § Production-Readiness Note for the assessment-required summary.
