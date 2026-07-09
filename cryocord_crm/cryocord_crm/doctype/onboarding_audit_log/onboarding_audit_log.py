# Copyright (c) 2026, Ini Teknologi and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document


class OnboardingAuditLog(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		action: DF.Data
		from_state: DF.Data | None
		performed_by: DF.Link
		performed_on: DF.Datetime
		reason: DF.SmallText | None
		storage_onboarding: DF.Link
		to_state: DF.Data
	# end: auto-generated types

	def validate(self) -> None:
		self._enforce_append_only()

	def before_update_after_submit(self) -> None:
		self._enforce_append_only()

	def on_trash(self) -> None:
		frappe.throw(_("Audit log entries cannot be deleted."), title=_("Immutable Audit Log"))

	def _enforce_append_only(self) -> None:
		if not self.is_new() and not frappe.flags.get("allow_audit_log_insert"):
			frappe.throw(_("Audit log entries cannot be modified."), title=_("Immutable Audit Log"))


def has_permission(
	doc: OnboardingAuditLog | None,
	ptype: str,
	user: str | None = None,
) -> bool | None:
	"""Audit logs are read-only for business users; inserts are server-side only."""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))

	if user == "Administrator":
		return None

	if ptype in ("create", "write", "delete"):
		return bool(frappe.flags.get("allow_audit_log_insert"))

	if ptype == "read":
		from cryocord_crm.utils.constants import BusinessRole

		if BusinessRole.SYSTEM_MANAGER in roles or BusinessRole.OPERATIONS_MANAGER in roles:
			return True

		if BusinessRole.SALES_OFFICER in roles and doc:
			return _sales_officer_can_read(doc, user)

		if BusinessRole.SALES_OFFICER in roles and not doc:
			return True

	if ptype in ("export", "print", "report"):
		return BusinessRole.SALES_OFFICER in roles or BusinessRole.OPERATIONS_MANAGER in roles

	return False


def get_permission_query_conditions(user: str | None = None) -> str | None:
	"""Sales Officers only see audit entries for their own onboarding cases."""
	user = user or frappe.session.user

	if user == "Administrator":
		return None

	roles = set(frappe.get_roles(user))
	from cryocord_crm.utils.constants import BusinessRole

	if BusinessRole.SYSTEM_MANAGER in roles or BusinessRole.OPERATIONS_MANAGER in roles:
		return None

	if BusinessRole.SALES_OFFICER in roles:
		return (
			"`tabOnboarding Audit Log`.storage_onboarding in ("
			f"select name from `tabStorage Onboarding` where sales_officer = {frappe.db.escape(user)}"
			")"
		)

	return "1=0"


def _sales_officer_can_read(doc: OnboardingAuditLog, user: str) -> bool:
	sales_officer = frappe.db.get_value("Storage Onboarding", doc.storage_onboarding, "sales_officer")
	return sales_officer == user
