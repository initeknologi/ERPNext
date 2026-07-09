# REST API — Storage Onboarding

Whitelisted API endpoints for CryoCord CRM assessment and integrations.

## Primary Assessment Endpoint

### `get_storage_onboarding_status`

Returns the current workflow state and append-only audit history for a Storage Onboarding case.

| Property | Value |
|---|---|
| Method | `cryocord_crm.api.onboarding.get_storage_onboarding_status` |
| HTTP | `GET` or `POST` |
| Auth | **Required** (`allow_guest=False`) |
| Permission | `Storage Onboarding` read + `Onboarding Audit Log` read |

### Request

```bash
curl -X POST https://your-site/api/method/cryocord_crm.api.onboarding.get_storage_onboarding_status \
  -H "Authorization: token <api_key>:<api_secret>" \
  -H "Content-Type: application/json" \
  -d '{"name": "SOB-2026-00001"}'
```

### Response

```json
{
  "message": {
    "name": "SOB-2026-00001",
    "workflow_state": "Pending Approval",
    "customer": "CUST-00001",
    "customer_name": "Acme Healthcare",
    "sales_officer": "sales@example.com",
    "company": "CryoCord Indonesia",
    "total_amount": 15000000,
    "currency": "IDR",
    "submitted_for_approval_on": "2026-07-09 10:00:00",
    "approved_by": null,
    "approved_on": null,
    "rejection_reason": null,
    "allowed_actions": ["approve", "reject"],
    "audit_history": [
      {
        "name": "a1b2c3...",
        "action": "create",
        "from_state": "",
        "to_state": "Draft",
        "reason": null,
        "performed_by": "sales@example.com",
        "performed_on": "2026-07-09 09:00:00"
      },
      {
        "action": "submit_for_approval",
        "from_state": "Draft",
        "to_state": "Pending Approval",
        "performed_by": "sales@example.com",
        "performed_on": "2026-07-09 10:00:00"
      }
    ]
  }
}
```

## Security Design

| Requirement | Implementation |
|---|---|
| `@frappe.whitelist()` | All endpoints decorated |
| `allow_guest=False` | Explicit on every endpoint — no anonymous access |
| Permission check | `doc.check_permission("read")` before returning data |
| No cross-user leak | Sales Officer cannot read other officers' cases (403) |
| Audit isolation | `frappe.get_list` on audit log respects `has_permission` hooks |
| Type annotations | All API functions typed (`require_type_annotated_api_methods`) |
| HTTP method restriction | Status = GET/POST; mutations = POST only |

## Permission Behavior

| User role | Can call API for | Audit history returned |
|---|---|---|
| Sales Officer | Own cases only | Own case audit entries |
| Operations Manager | All cases | All audit entries for that case |
| No role / Guest | **Denied** | — |

Unauthorized access returns Frappe standard `403 Forbidden` or `404 Not Found`.

## Workflow Mutation Endpoints

All require `POST` and authenticated session:

| Endpoint | Action |
|---|---|
| `submit_for_approval` | Draft → Pending Approval |
| `approve` | Pending Approval → Approved |
| `reject` | Pending Approval → Rejected |
| `reopen` | Rejected → Draft |
| `mark_ready` | Approved → Ready |
| `close` | Ready → Closed |

Each delegates to `apply_workflow_action()` with full workflow + separation-of-duties guards.

## Error Cases

| Scenario | Response |
|---|---|
| Missing `name` | `MandatoryError` |
| Case not found | `DoesNotExistError` |
| No read permission | `PermissionError` (403) |
| Guest / no session | `PermissionError` |

## Test Checklist

- [ ] Authenticated Sales Officer can fetch own case status + audit
- [ ] Sales Officer gets 403 for another officer's case
- [ ] Operations Manager can fetch any case
- [ ] Guest/unauthenticated request is rejected
- [ ] Audit history respects read permissions
- [ ] `allowed_actions` reflects role + separation of duties
