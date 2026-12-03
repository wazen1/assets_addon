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
		if (!data || column.fieldname !== "period_status") {
			return value;
		}
		const tone = {
			Past: "past",
			"Current Month": "now",
		}[data.period_status];
		const label = __(data.period_status);
		if (!tone) {
			return label;
		}
		return `<span class="ac-pill ac-pill--${tone}">${label}</span>`;
	},

	onload(report) {
		report.page.main.addClass("asset-card-report");
		const href = "/assets/assets_addon/css/asset_card.css";
		if (!document.querySelector(`link[data-asset-card]`)) {
			const link = document.createElement("link");
			link.rel = "stylesheet";
			link.href = href;
			link.dataset.assetCard = "1";
			document.head.appendChild(link);
		}
	},
};
