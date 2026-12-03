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
		{"label": _("Book Value"), "fieldname": "book_value", "fieldtype": "Currency", "width": 170},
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
	status_key = get_depreciation_status(asset, as_on=as_on) or ""
	summary = [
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
		{"label": _("Depreciation Status"), "value": _(status_key), "datatype": "Data"},
	]
	indicator = {"Depreciating": "Blue", "Cancelled": "Red"}.get(status_key)
	if indicator:
		summary[-1]["indicator"] = indicator
	return summary


STATUS_CLASS = {
	"Depreciating": "ac-status--live",
	"Not Started": "ac-status--wait",
	"Work In Progress": "ac-status--wait",
	"Fully Depreciated": "ac-status--done",
	"Sold": "ac-status--done",
	"Scrapped": "ac-status--done",
	"Cancelled": "ac-status--stop",
	"Not Depreciated": "ac-status--muted",
	"Draft": "ac-status--muted",
}


def get_card_message(asset, as_on):
	currency = frappe.get_cached_value("Company", asset.company, "default_currency")
	item_group = frappe.db.get_value("Item", asset.item_code, "item_group") if asset.item_code else None
	branch = frappe.db.get_value("Location", asset.location, "parent_location") if asset.location else None
	status_key = get_depreciation_status(asset, as_on=as_on) or ""

	def money(amount):
		return fmt_money(flt(amount), currency=currency)

	def shown_date(value):
		return formatdate(value) if value else None

	meta = [
		asset.name,
		asset.asset_category,
		asset.location,
		branch,
	]
	groups = [
		(
			_("Purchase"),
			[
				(_("Parent Item Group"), item_group),
				(_("Purchase Invoice"), asset.purchase_invoice),
				(_("Purchase Date"), shown_date(asset.purchase_date)),
				(_("Net Purchase Amount"), money(asset.net_purchase_amount)),
				(_("Salvage Value"), money(get_salvage_value(asset))),
			],
		),
		(
			_("Useful Life"),
			[
				(_("Available for Use Date"), shown_date(asset.available_for_use_date)),
				(_("Asset End Date"), shown_date(get_expected_end_date(asset))),
				(_("Useful Life (Months)"), get_useful_life_months(asset)),
				(_("Remaining Months"), get_remaining_months(asset, as_on=as_on)),
			],
		),
		(
			_("Depreciation"),
			[
				(_("Annual Depreciation Rate"), f"{flt(get_annual_depreciation_rate(asset), 2)}%"),
				(_("Monthly Depreciation"), money(get_monthly_depreciation_amount(asset))),
				(_("Total Accumulated Depreciation"), money(get_accumulated_depreciation(asset))),
				(_("Current Book Value"), money(get_book_value(asset))),
			],
		),
	]

	return _render_card(
		title=asset.asset_name or asset.name,
		kicker=_("Asset Card"),
		meta=meta,
		status=_(status_key) if status_key else "",
		status_class=STATUS_CLASS.get(status_key, "ac-status--muted"),
		groups=groups,
	)


def _render_card(title, kicker, meta, status, status_class, groups):
	meta_items = "".join(
		f"<li>{escape_html(str(item))}</li>" for item in meta if item not in (None, "")
	)
	group_html = "".join(_render_group(label, rows) for label, rows in groups)
	status_html = ""
	if status:
		status_html = f"<p class='ac-status {status_class}'>{escape_html(str(status))}</p>"

	return (
		"<article class='ac-card'>"
		"<header class='ac-head'>"
		"<div class='ac-identity'>"
		f"<p class='ac-kicker'>{escape_html(str(kicker))}</p>"
		f"<h2 class='ac-title'>{escape_html(str(title or '—'))}</h2>"
		f"<ul class='ac-meta'>{meta_items}</ul>"
		"</div>"
		f"{status_html}"
		"</header>"
		f"<div class='ac-groups'>{group_html}</div>"
		"</article>"
	)


def _render_group(label, rows):
	body = "".join(
		f"<dt>{escape_html(str(row_label))}</dt>"
		f"<dd>{escape_html(str(value if value not in (None, '') else '—'))}</dd>"
		for row_label, value in rows
	)
	return (
		"<section class='ac-group'>"
		f"<h3>{escape_html(str(label))}</h3>"
		f"<dl>{body}</dl>"
		"</section>"
	)
