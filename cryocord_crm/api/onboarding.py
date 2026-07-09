"""Whitelisted REST API for Storage Onboarding."""

from __future__ import annotations

from typing import Any

import frappe

from cryocord_crm.utils.api_response import (
	build_storage_onboarding_status_response,
	get_storage_onboarding_document,
)
from cryocord_crm.utils.workflow import apply_workflow_action, get_allowed_actions


@frappe.whitelist(methods=["GET", "POST"], allow_guest=False)
def get_storage_onboarding_status(name: str) -> dict[str, Any]:
	"""Return current workflow state and permission-filtered audit history.

	Primary assessment API endpoint. Requires authenticated session.
	Explicit permission check on Storage Onboarding and Onboarding Audit Log.
	"""
	return build_storage_onboarding_status_response(name)


@frappe.whitelist(methods=["GET", "POST"], allow_guest=False)
def get_onboarding_status(name: str) -> dict[str, Any]:
	"""Backward-compatible alias for get_storage_onboarding_status."""
	return get_storage_onboarding_status(name)


@frappe.whitelist(methods=["POST"], allow_guest=False)
def submit_for_approval(name: str) -> dict[str, str]:
	"""Move a Draft case to Pending Approval."""
	return apply_workflow_action(name, "submit_for_approval")


@frappe.whitelist(methods=["POST"], allow_guest=False)
def approve(name: str) -> dict[str, str]:
	"""Approve a case pending operations review."""
	return apply_workflow_action(name, "approve")


@frappe.whitelist(methods=["POST"], allow_guest=False)
def reject(name: str, reason: str) -> dict[str, str]:
	"""Reject a case with a mandatory reason."""
	return apply_workflow_action(name, "reject", reason=reason)


@frappe.whitelist(methods=["POST"], allow_guest=False)
def reopen(name: str) -> dict[str, str]:
	"""Reopen a rejected case back to Draft for correction."""
	return apply_workflow_action(name, "reopen")


@frappe.whitelist(methods=["POST"], allow_guest=False)
def mark_ready(name: str) -> dict[str, str]:
	"""Mark an approved case as ready for storage agreement."""
	return apply_workflow_action(name, "mark_ready")


@frappe.whitelist(methods=["POST"], allow_guest=False)
def close(name: str) -> dict[str, str]:
	"""Close a ready case."""
	return apply_workflow_action(name, "close")


@frappe.whitelist(methods=["GET", "POST"], allow_guest=False)
def get_workflow_actions(name: str) -> dict[str, Any]:
	"""Return allowed workflow actions for the current user and document."""
	doc = get_storage_onboarding_document(name)

	return {
		"name": doc.name,
		"workflow_state": doc.workflow_state,
		"allowed_actions": get_allowed_actions(doc),
	}
