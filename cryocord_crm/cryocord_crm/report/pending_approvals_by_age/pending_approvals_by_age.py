# Copyright (c) 2026, Ini Teknologi and contributors
# For license information, please see license.txt

from __future__ import annotations

from typing import Any

import frappe
from frappe import _
from frappe.utils import date_diff, flt, get_datetime, now_datetime

from cryocord_crm.utils.constants import OnboardingState


def execute(filters: dict | None = None) -> tuple[list[dict], list[dict], str | None, dict | None]:
	"""Return pending onboarding cases sorted by age (oldest first)."""
	filters = frappe._dict(filters or {})
	columns = get_columns()
	data = get_data(filters)
	message = get_summary_message(data)
	chart = get_age_distribution_chart(data)
	return columns, data, message, chart


def get_columns() -> list[dict[str, Any]]:
	return [
		{
			"fieldname": "name",
			"label": _("Case"),
			"fieldtype": "Link",
			"options": "Storage Onboarding",
			"width": 150,
		},
		{
			"fieldname": "customer",
			"label": _("Customer"),
			"fieldtype": "Link",
			"options": "Customer",
			"width": 140,
		},
		{
			"fieldname": "customer_name",
			"label": _("Customer Name"),
			"fieldtype": "Data",
			"width": 180,
		},
		{
			"fieldname": "sales_officer",
			"label": _("Sales Officer"),
			"fieldtype": "Link",
			"options": "User",
			"width": 140,
		},
		{
			"fieldname": "submitted_for_approval_on",
			"label": _("Submitted On"),
			"fieldtype": "Datetime",
			"width": 160,
		},
		{
			"fieldname": "age_days",
			"label": _("Age (Days)"),
			"fieldtype": "Int",
			"width": 100,
		},
		{
			"fieldname": "total_amount",
			"label": _("Total Amount"),
			"fieldtype": "Currency",
			"options": "currency",
			"width": 120,
		},
		{
			"fieldname": "company",
			"label": _("Company"),
			"fieldtype": "Link",
			"options": "Company",
			"width": 120,
		},
	]


def get_data(filters: frappe._dict) -> list[dict[str, Any]]:
	"""Fetch pending cases using permission-aware ORM, then apply report filters."""
	report_filters: dict[str, Any] = {
		"workflow_state": OnboardingState.PENDING_APPROVAL,
	}

	if filters.get("company"):
		report_filters["company"] = filters.company

	if filters.get("sales_officer"):
		report_filters["sales_officer"] = filters.sales_officer

	records = frappe.get_list(
		"Storage Onboarding",
		filters=report_filters,
		fields=[
			"name",
			"customer",
			"customer_name",
			"sales_officer",
			"submitted_for_approval_on",
			"total_amount",
			"company",
			"currency",
		],
		order_by="submitted_for_approval_on asc",
		limit_page_length=0,
	)

	now = now_datetime()
	rows: list[dict[str, Any]] = []

	for record in records:
		submitted_on = get_datetime(record.submitted_for_approval_on) if record.submitted_for_approval_on else None
		age_days = date_diff(now, submitted_on) if submitted_on else 0

		if filters.get("min_age_days") is not None and age_days < int(filters.min_age_days):
			continue

		if filters.get("max_age_days") is not None and age_days > int(filters.max_age_days):
			continue

		rows.append(
			{
				"name": record.name,
				"customer": record.customer,
				"customer_name": record.customer_name,
				"sales_officer": record.sales_officer,
				"submitted_for_approval_on": record.submitted_for_approval_on,
				"age_days": age_days,
				"total_amount": flt(record.total_amount),
				"company": record.company,
				"currency": record.currency,
			}
		)

	rows.sort(key=lambda row: (-row["age_days"], row["submitted_for_approval_on"] or ""))
	return rows


def get_summary_message(data: list[dict[str, Any]]) -> str | None:
	if not data:
		return _("No pending approvals found for the selected filters.")

	total_amount = sum(flt(row.get("total_amount")) for row in data)
	oldest_age = max(row.get("age_days", 0) for row in data)
	average_age = round(sum(row.get("age_days", 0) for row in data) / len(data), 1)

	return _("{0} pending case(s) | Oldest: {1} day(s) | Avg age: {2} day(s) | Total value: {3}").format(
		len(data),
		oldest_age,
		average_age,
		frappe.format_value(total_amount, {"fieldtype": "Currency"}),
	)


def get_age_distribution_chart(data: list[dict[str, Any]]) -> dict | None:
	if not data:
		return None

	buckets = {
		"0-1 days": 0,
		"2-3 days": 0,
		"4-7 days": 0,
		"8+ days": 0,
	}

	for row in data:
		age = row.get("age_days", 0)
		if age <= 1:
			buckets["0-1 days"] += 1
		elif age <= 3:
			buckets["2-3 days"] += 1
		elif age <= 7:
			buckets["4-7 days"] += 1
		else:
			buckets["8+ days"] += 1

	return {
		"data": {
			"labels": list(buckets.keys()),
			"datasets": [{"name": _("Pending Cases"), "values": list(buckets.values())}],
		},
		"type": "bar",
		"colors": ["#e74c3c"],
	}
