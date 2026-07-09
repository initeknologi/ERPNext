// Copyright (c) 2026, Ini Teknologi and contributors
// For license information, please see license.txt

frappe.query_reports["Pending Approvals by Age"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
		},
		{
			fieldname: "sales_officer",
			label: __("Sales Officer"),
			fieldtype: "Link",
			options: "User",
		},
		{
			fieldname: "min_age_days",
			label: __("Min Age (Days)"),
			fieldtype: "Int",
		},
		{
			fieldname: "max_age_days",
			label: __("Max Age (Days)"),
			fieldtype: "Int",
		},
	],

	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);

		if (column.fieldname === "age_days" && data.age_days >= 7) {
			value = `<span style="color:#e74c3c;font-weight:600">${data.age_days}</span>`;
		}

		return value;
	},
};
