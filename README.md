# CryoCord ERPNext / Frappe Assessment

Technical exercise submission for **ERPNext / Frappe Systems Developer** at PT CryoCord Indonesia.

This repository is a **custom Frappe app** (`cryocord_crm`) targeting **ERPNext v15**, implementing the CRM / customer-operations onboarding workflow described in the assessment brief.

## Scenario

When a prospective client moves from "interested" to "signed up for long-term storage," a sales officer requests operations approval for packages, pricing, and discounts. Today this happens over email with no audit trail. This app models that lifecycle inside ERPNext — from CRM handover through approval to "ready for storage agreement."

## Quick Install

Requires an existing [Bench](https://github.com/frappe/bench) with ERPNext v15:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app https://github.com/initeknologi/ERPNext --branch main
bench --site your-site.localhost install-app cryocord_crm
bench migrate
```

## Local Development (Linux / WSL2)

Frappe bench runs on Linux. On Windows, use **WSL2** (Ubuntu 22.04+ recommended):

```bash
# 1. Install WSL (from PowerShell as Administrator)
wsl --install -d Ubuntu-22.04

# 2. Inside WSL, install system dependencies
sudo apt update && sudo apt install -y python3-dev python3-pip python3-venv \
  git mariadb-server redis-server nodejs npm

# 3. Bootstrap bench + ERPNext + this app
chmod +x scripts/setup-bench.sh
./scripts/setup-bench.sh

# 4. Start dev server
cd ~/frappe-bench && bench start
```

Open `http://cryocord.localhost:8000` (default credentials: `Administrator` / `admin`).

## App Structure

```
.
├── cryocord_crm/              # Frappe app package
│   ├── api/                   # Whitelisted REST endpoints
│   ├── config/                # Desktop module config
│   ├── cryocord_crm/          # Business module (DocTypes, reports)
│   ├── patches/               # Database migration patches
│   ├── utils/                 # Constants, shared helpers
│   ├── hooks.py               # App integration (fixtures, doc_events)
│   ├── install.py             # Post-install ERPNext validation
│   └── patches.txt            # Patch registry
├── docs/                      # Assessment brief PDF
├── scripts/                   # Bench bootstrap scripts
└── pyproject.toml             # Build config + frappe-dependencies
```

## Best Practices Applied

| Practice | Implementation |
|---|---|
| Upgrade-safe | Custom app only — no ERPNext core edits |
| ERPNext reuse | `required_apps = ["erpnext"]`, links to standard `Customer` |
| Fixtures | Role/permission fixtures prepared in `hooks.py` |
| Patches | `patches.txt` with pre/post model sync sections |
| Type safety | `export_python_type_annotations = True` |
| API discipline | `require_type_annotated_api_methods = True` |
| Linting | Ruff config in `pyproject.toml`, `.editorconfig` |
| Separation of duties | DocPerm + `has_permission` + workflow guards |

## Progress

- [x] Repository initialized
- [x] Custom Frappe app scaffold (`cryocord_crm`)
- [x] Bench setup scripts
- [x] Workflow constants & transition map
- [x] Data model (Storage Onboarding + Requested Package child table)
- [x] Workflow state machine & server-side transition guards
- [x] Role permissions & separation of duties
- [x] Append-only audit log
- [x] Report (Pending Approvals by Age)
- [x] Whitelisted REST API endpoint (`get_storage_onboarding_status`)
- [ ] Design rationale README sections (production-readiness note)

## Reference

Assessment brief: [`docs/CryoCord_ERPFrappe_Assessment.pdf`](docs/CryoCord_ERPFrappe_Assessment.pdf)

Data model design: [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md)

Workflow state machine: [`docs/WORKFLOW.md`](docs/WORKFLOW.md)

Role & permission matrix: [`docs/PERMISSIONS.md`](docs/PERMISSIONS.md)

Audit log design: [`docs/AUDIT_LOG.md`](docs/AUDIT_LOG.md)

Reports: [`docs/REPORTS.md`](docs/REPORTS.md)

REST API: [`docs/API.md`](docs/API.md)

## Role & Permission Matrix

| Business role | Frappe role | Create | Edit draft (own) | Approve | Reject | Close | Separation rule | Enforcement |
|---|---|:---:|:---:|:---:|:---:|:---:|---|---|
| Sales Officer | Sales Officer | ✓ | ✓ | ✗ | ✗ | ✗ | Cannot approve/reject own case | DocPerm + Python |
| Operations Manager | Operations Manager | ✗ | ✗ | ✓ | ✓ | ✓ | Cannot approve/reject if creator | DocPerm + Python |

Full matrix with all transitions: [`docs/PERMISSIONS.md`](docs/PERMISSIONS.md)

## Submission

Public GitHub repository: https://github.com/initeknologi/ERPNext

Email CV + GitHub link to `aiprojects@cryocord.com.my` along with Jobstreet application.

## License

MIT — see [`license.txt`](license.txt)
