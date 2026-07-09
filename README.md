# CryoCord CRM — ERPNext / Frappe Assessment

Technical exercise submission for **ERPNext / Frappe Systems Developer** at PT CryoCord Indonesia.

Custom Frappe app (`cryocord_crm`) on **ERPNext v15** implementing the CRM / customer-operations onboarding workflow: sales requests operations approval for storage packages, pricing, and discounts — with auditable state transitions inside ERPNext.

**Repository:** https://github.com/initeknologi/ERPNext

---

## Setup

Requires [Bench](https://github.com/frappe/bench) with ERPNext v15:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app https://github.com/initeknologi/ERPNext --branch main
bench --site your-site.localhost install-app cryocord_crm
bench migrate
bench build --app cryocord_crm
```

**Local dev (WSL2 / Ubuntu 22.04+):**

```bash
chmod +x scripts/setup-bench.sh && ./scripts/setup-bench.sh
cd ~/frappe-bench && bench start
```

Assign roles after install:

```python
# bench --site your-site console
frappe.get_doc("User", "sales@example.com").add_roles("Sales Officer")
frappe.get_doc("User", "ops@example.com").add_roles("Operations Manager")
```

---

## What Was Built

| Component | DocType / File |
|---|---|
| Parent case | `Storage Onboarding` |
| Child table | `Requested Package` |
| Audit trail | `Onboarding Audit Log` |
| Report | Pending Approvals by Age |
| REST API | `get_storage_onboarding_status` |

---

## Design Rationale

Assessment requires explicit answers to six design questions.

### 1. Why reuse ERPNext `Customer` instead of creating a custom client master?

CryoCord's brief demands a **single system of record**. The standard `Customer` DocType is already the canonical client record across ERPNext CRM, sales, and accounting. Creating a parallel master would introduce duplicate data and require sync logic.

We link to `Customer` (required) and optionally to `Lead` / `Opportunity` for CRM handover context — reusing ERPNext modules rather than replacing them.

### 2. When is a child table used vs a separate linked DocType?

| Data | Structure | Why |
|---|---|---|
| Package lines | **Child table** (`Requested Package`) | Lines have no independent lifecycle; always edited in context of one case; inherit parent permissions |
| Audit history | **Separate DocType** (`Onboarding Audit Log`) | Must be append-only, independently queryable, with its own permission rules |

Child tables cannot be independently permissioned or immutably enforced — correct for line items, wrong for audit evidence.

### 3. Why is server-side validation still necessary if Frappe Workflow exists?

Frappe Workflow controls UI transitions but does not fully satisfy our requirements:

- **API safety** — `workflow_state` can be changed via direct REST calls
- **Separation of duties** — creator must not approve their own case
- **Business rules** — packages required before approval, rejection needs reason, Approved/Closed immutability

We use a custom `workflow_state` field with `apply_workflow_action()` and Python `validate()` guards. Workflow UI could be added later as a layer on top — not a replacement for server logic.

### 4. How are permissions enforced beyond hiding fields or buttons?

| Layer | Enforcement |
|---|---|
| **DocPerm** | Baseline create/read/write per role in DocType JSON |
| **`has_permission` hook** | State-aware write rules, ownership checks (`utils/permissions.py`) |
| **`permission_query_conditions`** | Sales Officers see only own cases in list views |
| **Workflow guards** | Role per action + creator ≠ approver (`utils/workflow.py`) |

Every API and save path calls `check_permission()` — hiding a button does not remove the attack surface.

### 5. What does the audit trail guarantee — and what does it not?

**Guarantees:**
- Append-only row for every workflow transition (who, when, from/to state, reason)
- Business users cannot edit or delete audit entries via UI/API
- Read access follows case ownership (Sales → own; Ops → all)

**Does NOT guarantee:**
- Protection against database administrator direct SQL tampering
- Protection against Frappe `Administrator` bypassing permission hooks
- Logging of non-transition field edits (parent `track_changes` covers that separately)

See [`docs/AUDIT_LOG.md`](docs/AUDIT_LOG.md) for hardening options.

### 6. How does the app stay upgrade-safe during ERPNext upgrades?

- All customisations live in the `cryocord_crm` app — **no ERPNext core edits**
- `required_apps = ["erpnext"]` in `hooks.py`
- Version constraints in `pyproject.toml` (`frappe` / `erpnext` v15)
- Roles shipped as **fixtures** (version-controlled, synced on migrate)
- Schema changes via **`patches.txt`** when DocType JSON is insufficient
- Deploy process: `bench migrate` → `bench build` → smoke test

---

## Role & Permission Matrix

Required assessment table. Each rule states its enforcement layer.

| Business role | Frappe role | Create | Read | Edit draft (own) | Edit draft (others) | Submit | Approve | Reject | Reopen | Mark ready | Close | Delete | Allowed workflow transitions | Enforcement |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|---|---|
| Sales Officer | Sales Officer | ✓ | own cases | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ (own) | ✓ (own) | ✗ | draft own | `submit_for_approval`, `reopen`, `mark_ready` | DocPerm + Python |
| Operations Manager | Operations Manager | ✗ | all cases | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ | `approve`, `reject`, `mark_ready`, `close` | DocPerm + Python |
| System support | System Manager | ✓ | all | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | all | DocPerm |
| **Separation of duties** | — | — | — | — | — | — | **✗ if creator** | **✗ if creator** | — | — | — | — | — | **Python** (`validate_separation_of_duties`) |

**Read scope:** Sales Officer = `sales_officer = session.user`; Operations Manager = all records.

Full transition matrix: [`docs/PERMISSIONS.md`](docs/PERMISSIONS.md)

---

## Production-Readiness Note

### What happens during `bench migrate`?

1. DocType JSON changes (Storage Onboarding, Audit Log, etc.) are synced to the database
2. Fixtures export/import runs — currently **Role** fixtures for Sales Officer and Operations Manager
3. `patches.txt` entries execute in order (pre/post model sync sections)
4. No manual UI configuration required for roles on a fresh staging site

### Which fixtures are synced?

```python
# hooks.py
fixtures = [{"dt": "Role", "filters": [["name", "in", ["Sales Officer", "Operations Manager"]]]}]
```

DocPerm permissions are defined in DocType JSON (`storage_onboarding.json`) and migrate automatically — not stored as Custom DocPerm fixtures.

### When to use a patch instead of a fixture?

| Use fixture | Use patch |
|---|---|
| Reference data (roles, custom fields) | One-time data migrations |
| Config that should be re-exportable | Transforming existing rows |
| Standard repeatable deploys | Irreversible schema/data changes |

### Backup before production deploy

```bash
# 1. Full site backup
bench --site production.site backup --with-files

# 2. Record current app versions
bench version > pre-deploy-versions.txt

# 3. Deploy on staging first
cd apps/ERPNext && git pull
bench --site staging.site migrate
bench --site staging.site migrate  # idempotency check
# Run smoke tests: create case → submit → approve → check audit log

# 4. Production deploy (maintenance window)
bench --site production.site migrate
bench build --app cryocord_crm
sudo supervisorctl restart all
```

### Restore if something went wrong

```bash
# List backups
ls sites/production.site/private/backups/

# Restore (destructive — replaces current site DB)
bench --site production.site restore \
  sites/production.site/private/backups/20260709_120000-production_site-database.sql.gz \
  --with-public-files sites/.../20260709_120000-production_site-files.tar \
  --with-private-files sites/.../20260709_120000-production_site-private-files.tar
```

Always test restore on staging before relying on it in production.

---

## Assumptions

- Single-company deployment; `company` defaults from user/global settings
- One `sales_officer` per case; no multi-owner collaboration
- ERPNext v15 on MariaDB 10.6+ via standard bench
- Roles assigned explicitly to users (not auto-assigned by department)
- Compliance frameworks (PDPA, PIC/S) handled at infrastructure/ops level

## With More Time

1. External immutable audit sink (S3 Object Lock / SIEM)
2. Database triggers preventing audit table mutations
3. Frappe Workflow as UI layer above existing Python guards
4. Print format for storage agreement PDF
5. CI/CD with automated tests and `ruff` linting
6. Indonesia e-invoicing integration at case closure

---

## Documentation Index

| Topic | Document |
|---|---|
| Assessment brief | [`docs/CryoCord_ERPFrappe_Assessment.pdf`](docs/CryoCord_ERPFrappe_Assessment.pdf) |
| Design rationale (extended) | [`docs/DESIGN_RATIONALE.md`](docs/DESIGN_RATIONALE.md) |
| Data model | [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) |
| Workflow state machine | [`docs/WORKFLOW.md`](docs/WORKFLOW.md) |
| Permissions | [`docs/PERMISSIONS.md`](docs/PERMISSIONS.md) |
| Audit log | [`docs/AUDIT_LOG.md`](docs/AUDIT_LOG.md) |
| Reports | [`docs/REPORTS.md`](docs/REPORTS.md) |
| REST API | [`docs/API.md`](docs/API.md) |

---

## Submission Checklist

- [x] Custom Frappe app (not UI exports)
- [x] Storage Onboarding + Requested Package child table, linked to Customer
- [x] Workflow with approval step and server-side transition guards
- [x] Two roles with separation of duties
- [x] Append-only audit log
- [x] Report: Pending Approvals by Age
- [x] Whitelisted REST API with permission check
- [x] Design rationale (6 questions)
- [x] Role & permission matrix
- [x] Production-readiness note

**Submit to:** `aiprojects@cryocord.com.my` + Jobstreet application

## License

MIT — see [`license.txt`](license.txt)
