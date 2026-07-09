"""Domain constants for CryoCord CRM workflow."""

from __future__ import annotations


class OnboardingState:
	"""Storage onboarding lifecycle states."""

	DRAFT = "Draft"
	PENDING_APPROVAL = "Pending Approval"
	APPROVED = "Approved"
	REJECTED = "Rejected"
	READY = "Ready"
	CLOSED = "Closed"

	ALL = (
		DRAFT,
		PENDING_APPROVAL,
		APPROVED,
		REJECTED,
		READY,
		CLOSED,
	)

	TERMINAL = (APPROVED, REJECTED, CLOSED)


# Valid state transitions — enforced server-side in DocType controller.
ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
	OnboardingState.DRAFT: (OnboardingState.PENDING_APPROVAL,),
	OnboardingState.PENDING_APPROVAL: (
		OnboardingState.APPROVED,
		OnboardingState.REJECTED,
	),
	OnboardingState.APPROVED: (OnboardingState.READY,),
	OnboardingState.REJECTED: (OnboardingState.DRAFT,),
	OnboardingState.READY: (OnboardingState.CLOSED,),
	OnboardingState.CLOSED: (),
}


class BusinessRole:
	"""Frappe roles used for separation of duties."""

	SALES_OFFICER = "Sales Officer"
	OPERATIONS_MANAGER = "Operations Manager"
