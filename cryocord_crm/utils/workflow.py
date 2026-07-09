"""Workflow state machine and transition guards for Storage Onboarding."""

from __future__ import annotations

from typing import TYPE_CHECKING

import frappe
from frappe import _

from cryocord_crm.utils.constants import (
	ACTION_ALLOWED_ROLES,
	ACTION_TARGETS,
	ALLOWED_TRANSITIONS,
	BusinessRole,
	LOCKED_DATA_STATES,
	OnboardingState,
	SEPARATION_OF_DUTIES_ACTIONS,
	WorkflowAction,
)

if TYPE_CHECKING:
	from cryocord_crm.cryocord_crm.doctype.storage_onboarding.storage_onboarding import StorageOnboarding


def validate_state_transition(previous_state: str | None, new_state: str) -> None:
	"""Block invalid workflow transitions server-side."""
	if not previous_state or previous_state == new_state:
		return

	allowed = ALLOWED_TRANSITIONS.get(previous_state, ())
	if new_state not in allowed:
		frappe.throw(
			_("Invalid workflow transition from {0} to {1}.").format(
				frappe.bold(previous_state),
				frappe.bold(new_state),
			),
			title=_("Workflow Error"),
		)


def get_allowed_actions(doc: StorageOnboarding, user: str | None = None) -> list[str]:
	"""Return workflow actions the user may perform on the current document."""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	actions: list[str] = []

	for action, target_state in ACTION_TARGETS.items():
		try:
			validate_state_transition(doc.workflow_state, target_state)
			validate_action_permission(action, user, roles)
			validate_separation_of_duties(doc, action, user)
			actions.append(action)
		except frappe.ValidationError:
			continue

	return actions


def validate_action_permission(
	action: str,
	user: str | None = None,
	roles: set[str] | None = None,
) -> None:
	"""Ensure the user has a role permitted to execute the workflow action."""
	user = user or frappe.session.user
	roles = roles or set(frappe.get_roles(user))
	allowed_roles = set(ACTION_ALLOWED_ROLES.get(action, ()))

	if not roles.intersection(allowed_roles):
		frappe.throw(
			_("You are not permitted to perform the {0} action.").format(frappe.bold(action)),
			frappe.PermissionError,
		)


def validate_separation_of_duties(
	doc: StorageOnboarding,
	action: str,
	user: str | None = None,
) -> None:
	"""Creator (sales officer) must not approve or reject their own case."""
	user = user or frappe.session.user

	if action not in SEPARATION_OF_DUTIES_ACTIONS:
		return

	from cryocord_crm.utils.permissions import creator_cannot_review

	if creator_cannot_review(doc, user) and BusinessRole.SYSTEM_MANAGER not in frappe.get_roles(user):
		frappe.throw(
			_("You cannot approve or reject a case you created."),
			frappe.PermissionError,
		)


def validate_direct_state_change(doc: StorageOnboarding, previous_state: str | None) -> None:
	"""Block manual edits to workflow_state — transitions must use workflow actions."""
	if doc.is_new():
		if doc.workflow_state != OnboardingState.DRAFT:
			frappe.throw(_("New onboarding cases must start in Draft state."))
		return

	if not previous_state or previous_state == doc.workflow_state:
		return

	if not getattr(doc.flags, "via_workflow_action", False):
		frappe.throw(
			_(
				"Workflow state cannot be changed directly. "
				"Use workflow action buttons or the transition API."
			),
			title=_("Workflow Error"),
		)


def is_data_locked_state(state: str) -> bool:
	"""Return True when business fields must not be edited."""
	return state in LOCKED_DATA_STATES


def is_immutable_state(state: str) -> bool:
	"""Return True when approved/closed financial data must not change."""
	return state in (OnboardingState.APPROVED, OnboardingState.CLOSED)


def requires_packages(state: str) -> bool:
	"""Return True when at least one package line is mandatory."""
	return state in (
		OnboardingState.PENDING_APPROVAL,
		OnboardingState.APPROVED,
		OnboardingState.READY,
		OnboardingState.CLOSED,
	)


def apply_workflow_action(
	docname: str,
	action: str,
	reason: str | None = None,
) -> dict[str, str]:
	"""Execute a controlled workflow transition and persist the document."""
	if action not in ACTION_TARGETS:
		frappe.throw(_("Unknown workflow action: {0}").format(action))

	doc: StorageOnboarding = frappe.get_doc("Storage Onboarding", docname)
	doc.check_permission("write")

	previous_state = doc.workflow_state
	target_state = ACTION_TARGETS[action]
	user = frappe.session.user
	roles = set(frappe.get_roles(user))

	validate_state_transition(previous_state, target_state)
	validate_action_permission(action, user, roles)
	validate_separation_of_duties(doc, action, user)

	if action == WorkflowAction.REJECT:
		if not reason:
			frappe.throw(_("Rejection reason is required."))
		doc.rejection_reason = reason.strip()

	doc.flags.via_workflow_action = True
	doc.flags.workflow_action = action
	doc.workflow_state = target_state
	doc.save()

	from cryocord_crm.utils.audit import log_audit_entry

	audit_reason = doc.rejection_reason if action == WorkflowAction.REJECT else None
	log_audit_entry(
		storage_onboarding=doc.name,
		action=action,
		from_state=previous_state,
		to_state=doc.workflow_state,
		reason=audit_reason,
		performed_by=user,
	)

	return {
		"name": doc.name,
		"action": action,
		"previous_state": previous_state,
		"workflow_state": doc.workflow_state,
	}
