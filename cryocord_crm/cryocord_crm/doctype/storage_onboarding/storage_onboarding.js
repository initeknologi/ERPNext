// Copyright (c) 2026, Ini Teknologi and contributors
// For license information, please see license.txt

frappe.ui.form.on("Storage Onboarding", {
	refresh(frm) {
		toggle_rejection_reason(frm);
	},

	workflow_state(frm) {
		toggle_rejection_reason(frm);
	},
});

frappe.ui.form.on("Requested Package", {
	rate(frm, cdt, cdn) {
		calculate_package_row(frm, cdt, cdn);
	},

	discount_percentage(frm, cdt, cdn) {
		calculate_package_row(frm, cdt, cdn);
	},

	quantity(frm, cdt, cdn) {
		calculate_package_row(frm, cdt, cdn);
	},

	requested_packages_remove(frm) {
		calculate_total_amount(frm);
	},
});

function toggle_rejection_reason(frm) {
	const is_rejected = frm.doc.workflow_state === "Rejected";
	frm.toggle_reqd("rejection_reason", is_rejected);
}

function calculate_package_row(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	const qty = flt(row.quantity) || 1;
	const net_rate = flt(row.rate) * (1 - flt(row.discount_percentage) / 100);

	row.net_rate = net_rate;
	row.amount = flt(net_rate) * qty;
	frm.refresh_field("requested_packages");
	calculate_total_amount(frm);
}

function calculate_total_amount(frm) {
	const total = (frm.doc.requested_packages || []).reduce(
		(sum, row) => sum + flt(row.amount),
		0,
	);
	frm.set_value("total_amount", total);
}
