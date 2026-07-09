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


class WorkflowAction:
	"""Explicit workflow actions — the only supported way to change state."""

	SUBMIT_FOR_APPROVAL = "submit_for_approval"
	APPROVE = "approve"
	REJECT = "reject"
	REOPEN = "reopen"
	MARK_READY = "mark_ready"
	CLOSE = "close"


class BusinessRole:
	"""Frappe roles used for separation of duties."""

	SALES_OFFICER = "Sales Officer"
	OPERATIONS_MANAGER = "Operations Manager"
	SYSTEM_MANAGER = "System Manager"


# Valid state transitions — enforced server-side in Python.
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

# Map workflow actions to their target states.
ACTION_TARGETS: dict[str, str] = {
	WorkflowAction.SUBMIT_FOR_APPROVAL: OnboardingState.PENDING_APPROVAL,
	WorkflowAction.APPROVE: OnboardingState.APPROVED,
	WorkflowAction.REJECT: OnboardingState.REJECTED,
	WorkflowAction.REOPEN: OnboardingState.DRAFT,
	WorkflowAction.MARK_READY: OnboardingState.READY,
	WorkflowAction.CLOSE: OnboardingState.CLOSED,
}

# Roles allowed to execute each workflow action.
ACTION_ALLOWED_ROLES: dict[str, tuple[str, ...]] = {
	WorkflowAction.SUBMIT_FOR_APPROVAL: (
		BusinessRole.SALES_OFFICER,
		BusinessRole.SYSTEM_MANAGER,
	),
	WorkflowAction.APPROVE: (
		BusinessRole.OPERATIONS_MANAGER,
		BusinessRole.SYSTEM_MANAGER,
	),
	WorkflowAction.REJECT: (
		BusinessRole.OPERATIONS_MANAGER,
		BusinessRole.SYSTEM_MANAGER,
	),
	WorkflowAction.REOPEN: (
		BusinessRole.SALES_OFFICER,
		BusinessRole.SYSTEM_MANAGER,
	),
	WorkflowAction.MARK_READY: (
		BusinessRole.SALES_OFFICER,
		BusinessRole.OPERATIONS_MANAGER,
		BusinessRole.SYSTEM_MANAGER,
	),
	WorkflowAction.CLOSE: (
		BusinessRole.OPERATIONS_MANAGER,
		BusinessRole.SYSTEM_MANAGER,
	),
}

# Actions that require separation of duties (creator cannot perform).
SEPARATION_OF_DUTIES_ACTIONS: tuple[str, ...] = (
	WorkflowAction.APPROVE,
	WorkflowAction.REJECT,
)

# States where business data must not be edited (only workflow actions allowed).
LOCKED_DATA_STATES: tuple[str, ...] = (
	OnboardingState.PENDING_APPROVAL,
	OnboardingState.APPROVED,
	OnboardingState.READY,
	OnboardingState.CLOSED,
)
