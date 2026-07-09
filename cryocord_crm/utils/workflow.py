"""Workflow transition helpers for Storage Onboarding."""

from __future__ import annotations

import frappe
from frappe import _

from cryocord_crm.utils.constants import ALLOWED_TRANSITIONS, OnboardingState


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


def is_immutable_state(state: str) -> bool:
	"""Return True when business data on the record must not change."""
	return state in (OnboardingState.APPROVED, OnboardingState.CLOSED)


def requires_packages(state: str) -> bool:
	"""Return True when at least one package line is mandatory."""
	return state in (
		OnboardingState.PENDING_APPROVAL,
		OnboardingState.APPROVED,
		OnboardingState.READY,
		OnboardingState.CLOSED,
	)
