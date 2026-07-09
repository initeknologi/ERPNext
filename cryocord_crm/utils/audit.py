"""Append-only audit logging for Storage Onboarding workflow transitions."""

from __future__ import annotations

import frappe
from frappe.utils import now_datetime


def log_audit_entry(
	storage_onboarding: str,
	action: str,
	from_state: str | None,
	to_state: str,
	reason: str | None = None,
	performed_by: str | None = None,
) -> str:
	"""Create an immutable audit log row for a workflow event."""
	performed_by = performed_by or frappe.session.user

	frappe.flags.allow_audit_log_insert = True
	try:
		entry = frappe.get_doc(
			{
				"doctype": "Onboarding Audit Log",
				"storage_onboarding": storage_onboarding,
				"action": action,
				"from_state": from_state or "",
				"to_state": to_state,
				"reason": reason,
				"performed_by": performed_by,
				"performed_on": now_datetime(),
			}
		)
		entry.insert(ignore_permissions=True)
		return entry.name
	finally:
		frappe.flags.allow_audit_log_insert = False


def get_audit_history(storage_onboarding: str) -> list[dict]:
	"""Return ordered audit entries for a Storage Onboarding case."""
	return get_audit_history_for_user(storage_onboarding, frappe.session.user)


def get_audit_history_for_user(storage_onboarding: str, user: str | None = None) -> list[dict]:
	"""Return audit entries visible to the given user (permission-aware)."""
	user = user or frappe.session.user

	# Permission-aware ORM — respects Onboarding Audit Log has_permission hooks.
	return frappe.get_list(
		"Onboarding Audit Log",
		filters={"storage_onboarding": storage_onboarding},
		fields=[
			"name",
			"action",
			"from_state",
			"to_state",
			"reason",
			"performed_by",
			"performed_on",
			"creation",
		],
		order_by="performed_on asc, creation asc",
		limit_page_length=0,
	)
