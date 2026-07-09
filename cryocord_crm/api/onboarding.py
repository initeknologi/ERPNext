"""Whitelisted workflow transition API for Storage Onboarding."""

from __future__ import annotations

import frappe

from cryocord_crm.utils.workflow import apply_workflow_action, get_allowed_actions


@frappe.whitelist()
def submit_for_approval(name: str) -> dict[str, str]:
	"""Move a Draft case to Pending Approval."""
	return apply_workflow_action(name, "submit_for_approval")


@frappe.whitelist()
def approve(name: str) -> dict[str, str]:
	"""Approve a case pending operations review."""
	return apply_workflow_action(name, "approve")


@frappe.whitelist()
def reject(name: str, reason: str) -> dict[str, str]:
	"""Reject a case with a mandatory reason."""
	return apply_workflow_action(name, "reject", reason=reason)


@frappe.whitelist()
def reopen(name: str) -> dict[str, str]:
	"""Reopen a rejected case back to Draft for correction."""
	return apply_workflow_action(name, "reopen")


@frappe.whitelist()
def mark_ready(name: str) -> dict[str, str]:
	"""Mark an approved case as ready for storage agreement."""
	return apply_workflow_action(name, "mark_ready")


@frappe.whitelist()
def close(name: str) -> dict[str, str]:
	"""Close a ready case."""
	return apply_workflow_action(name, "close")


@frappe.whitelist()
def get_workflow_actions(name: str) -> dict:
	"""Return allowed workflow actions for the current user and document."""
	doc = frappe.get_doc("Storage Onboarding", name)
	doc.check_permission("read")

	return {
		"name": doc.name,
		"workflow_state": doc.workflow_state,
		"allowed_actions": get_allowed_actions(doc),
	}


@frappe.whitelist()
def get_onboarding_status(name: str) -> dict:
	"""Return current workflow state and append-only audit history for a case."""
	from cryocord_crm.utils.audit import get_audit_history

	doc = frappe.get_doc("Storage Onboarding", name)
	doc.check_permission("read")

	return {
		"name": doc.name,
		"workflow_state": doc.workflow_state,
		"customer": doc.customer,
		"sales_officer": doc.sales_officer,
		"audit_history": get_audit_history(name),
	}
