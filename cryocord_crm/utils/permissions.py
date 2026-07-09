"""Document-level permission rules for Storage Onboarding."""

from __future__ import annotations

from typing import TYPE_CHECKING

import frappe

from cryocord_crm.utils.constants import BusinessRole, OnboardingState

if TYPE_CHECKING:
	from cryocord_crm.cryocord_crm.doctype.storage_onboarding.storage_onboarding import StorageOnboarding


def has_storage_onboarding_permission(
	doc: StorageOnboarding | None,
	ptype: str,
	user: str | None = None,
) -> bool | None:
	"""Scripted permission hook for Storage Onboarding.

	Return None to defer to standard DocPerm checks (System Manager).
	Return True/False to override for business roles.
	"""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))

	if user == "Administrator" or BusinessRole.SYSTEM_MANAGER in roles:
		return None

	if ptype == "select":
		ptype = "read"

	if not doc:
		return _has_global_permission(ptype, roles)

	if ptype == "read":
		return can_read(doc, user, roles)

	if ptype == "write":
		return can_write(doc, user, roles)

	if ptype == "delete":
		return can_delete(doc, user, roles)

	if ptype in ("export", "print", "report", "email", "share"):
		return BusinessRole.SALES_OFFICER in roles or BusinessRole.OPERATIONS_MANAGER in roles

	return False


def get_storage_onboarding_permission_query_conditions(user: str | None = None) -> str | None:
	"""Limit list views so Sales Officers only see their own cases."""
	user = user or frappe.session.user

	if user == "Administrator":
		return None

	roles = set(frappe.get_roles(user))

	if BusinessRole.SYSTEM_MANAGER in roles or BusinessRole.OPERATIONS_MANAGER in roles:
		return None

	if BusinessRole.SALES_OFFICER in roles:
		return f"`tabStorage Onboarding`.sales_officer = {frappe.db.escape(user)}"

	return "1=0"


def _has_global_permission(ptype: str, roles: set[str]) -> bool:
	if ptype == "create":
		return BusinessRole.SALES_OFFICER in roles

	if ptype == "read":
		return BusinessRole.SALES_OFFICER in roles or BusinessRole.OPERATIONS_MANAGER in roles

	return False


def can_read(doc: StorageOnboarding, user: str, roles: set[str]) -> bool:
	"""Operations sees all cases; Sales Officers see only their own."""
	if BusinessRole.OPERATIONS_MANAGER in roles:
		return True

	if BusinessRole.SALES_OFFICER in roles:
		return doc.sales_officer == user

	return False


def can_write(doc: StorageOnboarding, user: str, roles: set[str]) -> bool:
	"""Write permission aligned with workflow responsibilities."""
	# Separation of duties: creator cannot modify a case while it is pending review.
	if is_creator(doc, user) and doc.workflow_state == OnboardingState.PENDING_APPROVAL:
		return False

	if BusinessRole.OPERATIONS_MANAGER in roles:
		return doc.workflow_state in (
			OnboardingState.PENDING_APPROVAL,
			OnboardingState.APPROVED,
			OnboardingState.READY,
		)

	if BusinessRole.SALES_OFFICER in roles and doc.sales_officer == user:
		if doc.workflow_state in (OnboardingState.DRAFT, OnboardingState.REJECTED):
			return True
		if doc.workflow_state == OnboardingState.APPROVED:
			return True

	return False


def can_delete(doc: StorageOnboarding, user: str, roles: set[str]) -> bool:
	"""Only allow deleting own draft cases."""
	return (
		BusinessRole.SALES_OFFICER in roles
		and doc.sales_officer == user
		and doc.workflow_state == OnboardingState.DRAFT
	)


def is_creator(doc: StorageOnboarding, user: str | None = None) -> bool:
	"""Return True when the user created / owns the sales case."""
	user = user or frappe.session.user
	return doc.sales_officer == user


def creator_cannot_review(doc: StorageOnboarding, user: str | None = None) -> bool:
	"""Separation of duties: creator must not approve or reject their own case."""
	user = user or frappe.session.user
	return is_creator(doc, user)
