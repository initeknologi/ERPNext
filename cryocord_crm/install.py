"""Post-install hooks for CryoCord CRM."""

from __future__ import annotations

import frappe


def after_install() -> None:
	"""Validate dependencies after app installation."""
	validate_erpnext_installed()
	frappe.logger("cryocord_crm").info("CryoCord CRM installed successfully.")


def validate_erpnext_installed() -> None:
	"""Ensure ERPNext is present — this app reuses standard Customer records."""
	if "erpnext" not in frappe.get_installed_apps():
		frappe.throw(
			"CryoCord CRM requires ERPNext. Install ERPNext before installing this app.",
			title="Missing Dependency",
		)
