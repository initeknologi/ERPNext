"""Pricing helpers for requested package lines."""

from __future__ import annotations

from frappe.utils import flt


def calculate_package_amounts(
	rate: float,
	discount_percentage: float,
	quantity: int | float,
) -> tuple[float, float]:
	"""Return (net_rate, amount) for a package line."""
	qty = flt(quantity) or 1
	net_rate = flt(rate) * (1 - flt(discount_percentage) / 100)
	amount = flt(net_rate) * qty
	return net_rate, amount
