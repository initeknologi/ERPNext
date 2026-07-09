"""Post-install hooks for CryoCord CRM."""

from __future__ import annotations

import frappe

from cryocord_crm.utils.constants import BusinessRole


def after_install() -> None:
	"""Validate dependencies and bootstrap custom roles."""
	validate_erpnext_installed()
	ensure_custom_roles()
	frappe.logger("cryocord_crm").info("CryoCord CRM installed successfully.")


def validate_erpnext_installed() -> None:
	"""Ensure ERPNext is present — this app reuses standard Customer records."""
	if "erpnext" not in frappe.get_installed_apps():
		frappe.throw(
			"CryoCord CRM requires ERPNext. Install ERPNext before installing this app.",
			title="Missing Dependency",
		)


def ensure_custom_roles() -> None:
	"""Create workflow roles if they do not already exist."""
	for role_name in (BusinessRole.SALES_OFFICER, BusinessRole.OPERATIONS_MANAGER):
		if frappe.db.exists("Role", role_name):
			continue

		frappe.get_doc(
			{
				"doctype": "Role",
				"role_name": role_name,
				"desk_access": 1,
			}
		).insert(ignore_permissions=True)
