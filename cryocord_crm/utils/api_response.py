"""API response builders for CryoCord CRM whitelisted endpoints."""

from __future__ import annotations

from typing import Any

import frappe
from frappe import _
from frappe.model.document import Document

from cryocord_crm.utils.audit import get_audit_history_for_user
from cryocord_crm.utils.workflow import get_allowed_actions


def get_storage_onboarding_document(name: str) -> Document:
	"""Load a case and enforce read permission before returning any API data."""
	if not name:
		frappe.throw(_("Case name is required."), frappe.MandatoryError)

	if not frappe.db.exists("Storage Onboarding", name):
		frappe.throw(
			_("Storage Onboarding {0} does not exist.").format(name),
			frappe.DoesNotExistError,
		)

	doc = frappe.get_doc("Storage Onboarding", name)
	doc.check_permission("read")
	return doc


def build_storage_onboarding_status_response(name: str) -> dict[str, Any]:
	"""Build the assessment API payload: state, metadata, and permission-filtered audit."""
	doc = get_storage_onboarding_document(name)
	user = frappe.session.user

	return {
		"name": doc.name,
		"workflow_state": doc.workflow_state,
		"customer": doc.customer,
		"customer_name": doc.customer_name,
		"sales_officer": doc.sales_officer,
		"company": doc.company,
		"total_amount": doc.total_amount,
		"currency": doc.currency,
		"submitted_for_approval_on": doc.submitted_for_approval_on,
		"approved_by": doc.approved_by,
		"approved_on": doc.approved_on,
		"rejection_reason": doc.rejection_reason,
		"allowed_actions": get_allowed_actions(doc, user),
		"audit_history": get_audit_history_for_user(name, user),
	}
