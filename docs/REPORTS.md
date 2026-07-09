# Reports — CryoCord CRM

## Pending Approvals by Age

Script Report for operations managers to monitor onboarding cases awaiting approval.

### Access

| Role | Can run report |
|---|---|
| Operations Manager | Yes — sees all pending cases |
| Sales Officer | Yes — sees own cases only (via DocType permissions) |
| System Manager | Yes |

### Columns

| Column | Description |
|---|---|
| Case | Storage Onboarding ID |
| Customer | Linked ERPNext Customer |
| Sales Officer | Case owner |
| Submitted On | When case entered Pending Approval |
| Age (Days) | Days since submission |
| Total Amount | Case value |

### Filters

- **Company** — filter by company
- **Sales Officer** — filter by case owner
- **Min/Max Age (Days)** — filter by approval wait time

### Design decisions

1. **Script Report over Query Report** — age buckets, summary message, and chart require Python logic
2. **`frappe.get_list` over raw SQL** — respects `has_permission` and `permission_query_conditions` on Storage Onboarding
3. **Sort by age DESC** — oldest (most urgent) cases appear first
4. **Summary + chart** — operations dashboard at a glance

### How to run

```
Desk → CryoCord CRM → Pending Approvals by Age
```

Or search "Pending Approvals by Age" in Awesomebar.

### Test checklist

- [ ] Pending cases appear with correct age calculation
- [ ] Approved/Closed cases are excluded
- [ ] Sales Officer only sees own pending cases
- [ ] Operations Manager sees all pending cases
- [ ] Min/max age filters work
- [ ] Summary message shows totals
- [ ] Chart displays age distribution
