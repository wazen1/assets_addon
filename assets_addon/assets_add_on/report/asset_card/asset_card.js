// Copyright (c) 2026, erp16 and contributors
// For license information, please see license.txt

frappe.query_reports["Asset Card"] = {
	filters: [
		{
			fieldname: "asset",
			label: __("Asset"),
			fieldtype: "Link",
			options: "Asset",
			reqd: 1,
		},
		{
			fieldname: "as_on_date",
			label: __("As On Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
	],
	formatter: function (value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "period_status" && data) {
			if (data.period_status === "Past") {
				value = `<span class="text-muted">${value}</span>`;
			} else if (data.period_status === "Current Month") {
				value = `<span style="font-weight: 600; color: var(--blue-600)">${value}</span>`;
			}
		}
		return value;
	},
};
