# Copyright (c) 2026, Ini Teknologi and contributors
# For license information, please see license.txt

from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, now_datetime

from cryocord_crm.utils.constants import OnboardingState, WorkflowAction
from cryocord_crm.utils.pricing import calculate_package_amounts
from cryocord_crm.utils.workflow import (
	is_data_locked_state,
	is_immutable_state,
	requires_packages,
	validate_action_permission,
	validate_direct_state_change,
	validate_separation_of_duties,
	validate_state_transition,
)


IMMUTABLE_FIELDS = (
	"customer",
	"lead",
	"opportunity",
	"company",
	"requested_packages",
	"currency",
	"total_amount",
	"sales_officer",
)


class StorageOnboarding(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from cryocord_crm.cryocord_crm.doctype.requested_package.requested_package import RequestedPackage
		from frappe.types import DF

		approved_by: DF.Link | None
		approved_on: DF.Datetime | None
		company: DF.Link
		currency: DF.Link
		customer: DF.Link
		customer_name: DF.Data | None
		lead: DF.Link | None
		naming_series: DF.Literal["SOB-.YYYY.-"]
		notes: DF.SmallText | None
		opportunity: DF.Link | None
		rejection_reason: DF.SmallText | None
		requested_on: DF.Date
		requested_packages: DF.Table[RequestedPackage]
		sales_officer: DF.Link
		storage_term_years: DF.Int
		submitted_for_approval_on: DF.Datetime | None
		total_amount: DF.Currency
		workflow_state: DF.Literal[
			"Draft",
			"Pending Approval",
			"Approved",
			"Rejected",
			"Ready",
			"Closed",
		]
	# end: auto-generated types

	def validate(self) -> None:
		self._set_defaults()
		self._calculate_package_amounts()
		self._calculate_totals()
		self._validate_customer_link()
		self._validate_packages()
		self._validate_workflow_transition()
		self._validate_business_rules()
		self._validate_locked_fields()

	def before_save(self) -> None:
		self._stamp_workflow_metadata()

	def after_insert(self) -> None:
		self._log_creation_audit_entry()

	def _log_creation_audit_entry(self) -> None:
		from cryocord_crm.utils.audit import log_audit_entry

		log_audit_entry(
			storage_onboarding=self.name,
			action="create",
			from_state=None,
			to_state=self.workflow_state,
		)

	def _set_defaults(self) -> None:
		if not self.company:
			self.company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
				"Global Defaults", "default_company"
			)
		if not self.currency and self.company:
			self.currency = frappe.get_cached_value("Company", self.company, "default_currency")

	def _calculate_package_amounts(self) -> None:
		for row in self.requested_packages:
			row.net_rate, row.amount = calculate_package_amounts(
				row.rate,
				row.discount_percentage,
				row.quantity,
			)

	def _calculate_totals(self) -> None:
		self.total_amount = sum(flt(row.amount) for row in self.requested_packages)

	def _validate_customer_link(self) -> None:
		if not self.customer:
			return

		if not frappe.db.exists("Customer", self.customer):
			frappe.throw(_("Customer {0} does not exist.").format(self.customer))

		if self.lead and not frappe.db.exists("Lead", self.lead):
			frappe.throw(_("Lead {0} does not exist.").format(self.lead))

		if self.opportunity and not frappe.db.exists("Opportunity", self.opportunity):
			frappe.throw(_("Opportunity {0} does not exist.").format(self.opportunity))

	def _validate_packages(self) -> None:
		if requires_packages(self.workflow_state) and not self.requested_packages:
			frappe.throw(_("Add at least one requested package before moving to {0}.").format(
				self.workflow_state
			))

		for row in self.requested_packages:
			if flt(row.rate) < 0:
				frappe.throw(_("Rate cannot be negative on row {0}.").format(row.idx))
			if flt(row.quantity) <= 0:
				frappe.throw(_("Quantity must be greater than zero on row {0}.").format(row.idx))
			if flt(row.discount_percentage) < 0 or flt(row.discount_percentage) > 100:
				frappe.throw(_("Discount must be between 0 and 100 on row {0}.").format(row.idx))
			if flt(row.amount) < 0:
				frappe.throw(_("Amount cannot be negative on row {0}.").format(row.idx))

	def _validate_workflow_transition(self) -> None:
		previous_state = None if self.is_new() else frappe.db.get_value(
			self.doctype, self.name, "workflow_state"
		)

		validate_direct_state_change(self, previous_state)

		if self.is_new() or not previous_state or previous_state == self.workflow_state:
			return

		validate_state_transition(previous_state, self.workflow_state)

		action = getattr(self.flags, "workflow_action", None)
		if action:
			validate_action_permission(action, frappe.session.user)
			validate_separation_of_duties(self, action, frappe.session.user)

	def _validate_business_rules(self) -> None:
		action = getattr(self.flags, "workflow_action", None)

		if action == WorkflowAction.REJECT and not self.rejection_reason:
			frappe.throw(_("Rejection reason is required when rejecting an onboarding case."))

		if self.workflow_state in (OnboardingState.APPROVED, OnboardingState.READY, OnboardingState.CLOSED):
			if flt(self.total_amount) <= 0:
				frappe.throw(_("Approved onboarding cases must have a total amount greater than zero."))

	def _validate_locked_fields(self) -> None:
		if self.is_new():
			return

		previous_state = frappe.db.get_value(self.doctype, self.name, "workflow_state")
		if not is_data_locked_state(previous_state) and not is_immutable_state(previous_state):
			return

		previous_doc = frappe.get_doc(self.doctype, self.name)
		for fieldname in IMMUTABLE_FIELDS:
			if fieldname == "requested_packages":
				continue
			if previous_doc.get(fieldname) != self.get(fieldname):
				frappe.throw(
					_("Cannot modify {0} while the case is in {1} state.").format(
						frappe.bold(fieldname),
						frappe.bold(previous_state),
					)
				)

		if self._packages_changed(previous_doc):
			frappe.throw(
				_("Cannot modify requested packages while the case is in {0} state.").format(
					frappe.bold(previous_state),
				)
			)

	def _packages_changed(self, previous_doc: Document) -> bool:
		def normalize_rows(rows: list) -> list[dict]:
			return [
				{
					"package_name": row.package_name,
					"storage_service_type": row.storage_service_type,
					"quantity": row.quantity,
					"rate": flt(row.rate),
					"discount_percentage": flt(row.discount_percentage),
				}
				for row in rows
			]

		return normalize_rows(previous_doc.requested_packages) != normalize_rows(self.requested_packages)

	def _stamp_workflow_metadata(self) -> None:
		if self.is_new():
			return

		previous_state = frappe.db.get_value(self.doctype, self.name, "workflow_state")
		action = getattr(self.flags, "workflow_action", None)

		if (
			action == WorkflowAction.SUBMIT_FOR_APPROVAL
			or (
				previous_state != OnboardingState.PENDING_APPROVAL
				and self.workflow_state == OnboardingState.PENDING_APPROVAL
			)
		):
			self.submitted_for_approval_on = now_datetime()

		if (
			action == WorkflowAction.APPROVE
			or (
				previous_state != OnboardingState.APPROVED
				and self.workflow_state == OnboardingState.APPROVED
			)
		):
			self.approved_by = frappe.session.user
			self.approved_on = now_datetime()

		if self.workflow_state != OnboardingState.REJECTED:
			self.rejection_reason = None


def has_permission(
	doc: "StorageOnboarding | None",
	ptype: str,
	user: str | None = None,
) -> bool | None:
	from cryocord_crm.utils.permissions import has_storage_onboarding_permission

	return has_storage_onboarding_permission(doc, ptype, user)


def get_permission_query_conditions(user: str | None = None) -> str | None:
	from cryocord_crm.utils.permissions import get_storage_onboarding_permission_query_conditions

	return get_storage_onboarding_permission_query_conditions(user)
