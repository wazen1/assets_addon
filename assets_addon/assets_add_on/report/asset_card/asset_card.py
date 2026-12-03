# Copyright (c) 2026, erp16 and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import cint, escape_html, flt, fmt_money, formatdate, getdate

from assets_addon.asset_card import (
	get_accumulated_depreciation,
	get_annual_depreciation_rate,
	get_book_value,
	get_depreciation_status,
	get_expected_end_date,
	get_monthly_depreciation_amount,
	get_remaining_months,
	get_salvage_value,
	get_schedule_rows_with_status,
	get_useful_life_months,
)


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.get("asset"):
		return get_columns(), [], _("Select an Asset to view its card.")

	frappe.has_permission("Asset", "read", doc=filters.asset, throw=True)
	asset = frappe.get_doc("Asset", filters.asset)
	as_on = getdate(filters.as_on_date)

	data = get_schedule_rows_with_status(asset, as_on=as_on)
	message = get_card_message(asset, as_on)
	summary = get_report_summary(asset, as_on)
	return get_columns(), data, message, None, summary


def get_columns():
	return [
		{"label": _("No."), "fieldname": "idx", "fieldtype": "Int", "width": 60},
		{"label": _("Schedule Date"), "fieldname": "schedule_date", "fieldtype": "Date", "width": 130},
		{
			"label": _("Depreciation Amount"),
			"fieldname": "depreciation_amount",
			"fieldtype": "Currency",
			"width": 150,
		},
		{
			"label": _("Accumulated Depreciation Amount"),
			"fieldname": "accumulated_depreciation_amount",
			"fieldtype": "Currency",
			"width": 190,
		},
		{"label": _("Book Value"), "fieldname": "book_value", "fieldtype": "Currency", "width": 140},
		{"label": _("Status"), "fieldname": "period_status", "fieldtype": "Data", "width": 130},
		{
			"label": _("Journal Entry"),
			"fieldname": "journal_entry",
			"fieldtype": "Link",
			"options": "Journal Entry",
			"width": 160,
		},
	]


def get_report_summary(asset, as_on):
	currency = frappe.get_cached_value("Company", asset.company, "default_currency")
	status = _(get_depreciation_status(asset, as_on=as_on) or "")
	return [
		{
			"label": _("Monthly Depreciation"),
			"value": get_monthly_depreciation_amount(asset),
			"datatype": "Currency",
			"currency": currency,
		},
		{
			"label": _("Remaining Months"),
			"value": cint(get_remaining_months(asset, as_on=as_on)),
			"datatype": "Int",
		},
		{
			"label": _("Current Book Value"),
			"value": get_book_value(asset),
			"datatype": "Currency",
			"currency": currency,
		},
		{"label": _("Depreciation Status"), "value": status, "datatype": "Data"},
	]


def get_card_message(asset, as_on):
	currency = frappe.get_cached_value("Company", asset.company, "default_currency")
	item_group = frappe.db.get_value("Item", asset.item_code, "item_group") if asset.item_code else None
	branch = frappe.db.get_value("Location", asset.location, "parent_location") if asset.location else None

	def money(amount):
		return fmt_money(flt(amount), currency=currency)

	pairs = [
		(_("Asset"), asset.name),
		(_("Asset Name"), asset.asset_name),
		(_("Asset Category"), asset.asset_category),
		(_("Parent Item Group"), item_group),
		(_("Location"), asset.location),
		(_("Branch / Building"), branch),
		(_("Purchase Invoice"), asset.purchase_invoice),
		(_("Purchase Date"), formatdate(asset.purchase_date)),
		(_("Available for Use Date"), formatdate(asset.available_for_use_date)),
		(_("Asset End Date"), formatdate(get_expected_end_date(asset))),
		(_("Net Purchase Amount"), money(asset.net_purchase_amount)),
		(_("Salvage Value"), money(get_salvage_value(asset))),
		(_("Annual Depreciation Rate"), f"{flt(get_annual_depreciation_rate(asset), 2)}%"),
		(_("Useful Life (Months)"), get_useful_life_months(asset)),
		(_("Remaining Months"), get_remaining_months(asset, as_on=as_on)),
		(_("Monthly Depreciation"), money(get_monthly_depreciation_amount(asset))),
		(_("Total Accumulated Depreciation"), money(get_accumulated_depreciation(asset))),
		(_("Current Book Value"), money(get_book_value(asset))),
		(_("Depreciation Status"), _(get_depreciation_status(asset, as_on=as_on) or "")),
	]

	cells = []
	for i in range(0, len(pairs), 2):
		left_label, left_value = pairs[i]
		right = pairs[i + 1] if i + 1 < len(pairs) else ("", "")
		cells.append(
			"<tr>"
			f"<td class='text-muted'>{escape_html(str(left_label))}</td>"
			f"<td><strong>{escape_html(str(left_value or '—'))}</strong></td>"
			f"<td class='text-muted'>{escape_html(str(right[0]))}</td>"
			f"<td><strong>{escape_html(str(right[1] or '—'))}</strong></td>"
			"</tr>"
		)

	title = escape_html(_("Asset Card"))
	return (
		f"<h4 style='margin: 0 0 12px 0'>{title}</h4>"
		"<table class='table table-bordered' style='margin-bottom: 0'>"
		+ "".join(cells)
		+ "</table>"
	)
