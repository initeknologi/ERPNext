// Copyright (c) 2026, Ini Teknologi and contributors
// For license information, please see license.txt

const WORKFLOW_ACTIONS = {
	submit_for_approval: {
		label: __("Submit for Approval"),
		method: "cryocord_crm.api.onboarding.submit_for_approval",
		confirm: __("Submit this case for operations approval?"),
	},
	approve: {
		label: __("Approve"),
		method: "cryocord_crm.api.onboarding.approve",
		confirm: __("Approve this onboarding case?"),
	},
	reject: {
		label: __("Reject"),
		method: "cryocord_crm.api.onboarding.reject",
		prompt_for_reason: true,
	},
	reopen: {
		label: __("Reopen to Draft"),
		method: "cryocord_crm.api.onboarding.reopen",
		confirm: __("Reopen this rejected case for correction?"),
	},
	mark_ready: {
		label: __("Mark Ready"),
		method: "cryocord_crm.api.onboarding.mark_ready",
		confirm: __("Mark this case as ready for storage agreement?"),
	},
	close: {
		label: __("Close"),
		method: "cryocord_crm.api.onboarding.close",
		confirm: __("Close this onboarding case?"),
	},
};

frappe.ui.form.on("Storage Onboarding", {
	refresh(frm) {
		frm.set_df_property("workflow_state", "read_only", 1);
		toggle_rejection_reason(frm);
		set_field_editability(frm);
		setup_workflow_actions(frm);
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

function setup_workflow_actions(frm) {
	if (frm.is_new()) {
		return;
	}

	frappe.call({
		method: "cryocord_crm.api.onboarding.get_workflow_actions",
		args: { name: frm.doc.name },
		callback(r) {
			const actions = (r.message && r.message.allowed_actions) || [];
			actions.forEach((action) => add_workflow_button(frm, action));
		},
	});
}

function add_workflow_button(frm, action) {
	const config = WORKFLOW_ACTIONS[action];
	if (!config) {
		return;
	}

	frm.add_custom_button(config.label, () => execute_workflow_action(frm, action, config));
}

function execute_workflow_action(frm, action, config) {
	const run_action = (extra_args = {}) => {
		frappe.call({
			method: config.method,
			args: { name: frm.doc.name, ...extra_args },
			freeze: true,
			freeze_message: __("Applying workflow action..."),
			callback(r) {
				if (!r.exc) {
					frappe.show_alert({
						message: __("Workflow updated to {0}", [r.message.workflow_state]),
						indicator: "green",
					});
					frm.reload_doc();
				}
			},
		});
	};

	if (config.prompt_for_reason) {
		frappe.prompt(
			[
				{
					fieldname: "reason",
					fieldtype: "Small Text",
					label: __("Rejection Reason"),
					reqd: 1,
				},
			],
			(values) => run_action({ reason: values.reason }),
			__("Reject Onboarding Case"),
			__("Reject"),
		);
		return;
	}

	if (config.confirm) {
		frappe.confirm(config.confirm, () => run_action());
		return;
	}

	run_action();
}

function set_field_editability(frm) {
	const locked_states = ["Pending Approval", "Approved", "Ready", "Closed"];
	const is_locked = locked_states.includes(frm.doc.workflow_state);

	[
		"customer",
		"lead",
		"opportunity",
		"company",
		"sales_officer",
		"requested_on",
		"storage_term_years",
		"requested_packages",
		"currency",
		"notes",
	].forEach((fieldname) => {
		frm.set_df_property(fieldname, "read_only", is_locked);
	});
}

function toggle_rejection_reason(frm) {
	const is_rejected = frm.doc.workflow_state === "Rejected";
	frm.toggle_display("rejection_reason", is_rejected);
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
