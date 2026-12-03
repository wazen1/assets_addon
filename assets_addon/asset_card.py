# Copyright (c) 2026, erp16 and contributors
# For license information, please see license.txt

from frappe.utils import add_months, cint, flt, get_last_day, getdate, today


def get_card_finance_book(asset):
	if not asset.get("finance_books"):
		return None

	idx = 0
	getter = getattr(type(asset), "get_default_finance_book_idx", None)
	if callable(getter):
		idx = getter(asset) or 0
	if idx >= len(asset.finance_books):
		idx = 0
	return asset.finance_books[idx]


def get_depreciation_start_date(asset):
	finance_book = get_card_finance_book(asset)
	if finance_book and finance_book.depreciation_start_date:
		return getdate(finance_book.depreciation_start_date)
	if asset.available_for_use_date:
		return getdate(asset.available_for_use_date)
	if asset.purchase_date:
		return getdate(asset.purchase_date)
	return None


def get_useful_life_months(asset):
	finance_book = get_card_finance_book(asset)
	if not finance_book:
		return None

	total = cint(finance_book.total_number_of_depreciations)
	frequency = cint(finance_book.frequency_of_depreciation)
	if not total or not frequency:
		return None
	return total * frequency


def get_expected_end_date(asset):
	rows = get_active_schedule_rows(asset)
	if rows:
		return getdate(rows[-1].schedule_date)

	start = get_depreciation_start_date(asset)
	months = get_useful_life_months(asset)
	if not start or not months:
		return None
	return get_last_day(add_months(start, months - 1))


def get_remaining_months(asset, as_on=None):
	as_on = getdate(as_on or today())
	current_month_start = as_on.replace(day=1)

	rows = get_schedule_rows_with_status(asset, as_on=as_on)
	if rows:
		return sum(1 for row in rows if getdate(row["schedule_date"]) >= current_month_start)

	end_date = get_expected_end_date(asset)
	if not end_date:
		return None

	as_on_eom = get_last_day(as_on)
	if as_on_eom > end_date:
		return 0
	return (end_date.year - as_on_eom.year) * 12 + (end_date.month - as_on_eom.month) + 1


def get_salvage_value(asset):
	finance_book = get_card_finance_book(asset)
	if not finance_book:
		return 0
	return flt(finance_book.expected_value_after_useful_life)


def get_amount_precision(asset):
	precision_fn = getattr(type(asset), "precision", None)
	if callable(precision_fn):
		return precision_fn(asset, "net_purchase_amount")
	return 2


def get_monthly_depreciation_amount(asset):
	months = get_useful_life_months(asset)
	if not months:
		return 0

	cost = flt(asset.net_purchase_amount)
	salvage = get_salvage_value(asset)
	return flt((cost - salvage) / months, get_amount_precision(asset))


def get_annual_depreciation_rate(asset):
	finance_book = get_card_finance_book(asset)
	if not finance_book:
		return 0

	if finance_book.depreciation_method == "Written Down Value" and flt(finance_book.rate_of_depreciation):
		return flt(finance_book.rate_of_depreciation)

	months = get_useful_life_months(asset)
	cost = flt(asset.net_purchase_amount)
	if not months or not cost:
		return 0

	salvage = get_salvage_value(asset)
	return flt(((cost - salvage) / cost) * (12 / months) * 100, 2)


def get_book_value(asset):
	if cint(asset.docstatus) == 1:
		if asset.calculate_depreciation and asset.get("finance_books"):
			getter = getattr(type(asset), "get_value_after_depreciation", None)
			if callable(getter):
				return flt(getter(asset))
		return flt(asset.value_after_depreciation)

	return flt(asset.net_purchase_amount) - flt(asset.opening_accumulated_depreciation)


def get_accumulated_depreciation(asset):
	cost = flt(asset.total_asset_cost) or flt(asset.net_purchase_amount)
	return flt(cost - get_book_value(asset), get_amount_precision(asset))


def get_depreciation_status(asset, as_on=None):
	status = asset.status
	if status in ("Sold", "Scrapped", "Cancelled", "Draft", "Work In Progress"):
		return status
	if not asset.calculate_depreciation:
		if cint(asset.is_fully_depreciated):
			return "Fully Depreciated"
		return "Not Depreciated"

	remaining = get_remaining_months(asset, as_on=as_on)
	if remaining == 0:
		return "Fully Depreciated"

	useful_life = get_useful_life_months(asset)
	if useful_life and remaining == useful_life:
		return "Not Started"
	return "Depreciating"


def get_schedule_period_status(schedule_date, as_on=None):
	as_on = getdate(as_on or today())
	schedule_date = getdate(schedule_date)
	if (schedule_date.year, schedule_date.month) < (as_on.year, as_on.month):
		return "Past"
	if (schedule_date.year, schedule_date.month) == (as_on.year, as_on.month):
		return "Current Month"
	return "Upcoming"


def get_active_schedule_rows(asset):
	if not asset or not asset.name or (callable(getattr(asset, "is_new", None)) and asset.is_new()):
		return []

	cached = asset.flags.get("asset_card_schedule_rows") if getattr(asset, "flags", None) else None
	if cached is not None:
		return cached

	from erpnext.assets.doctype.asset_depreciation_schedule.asset_depreciation_schedule import (
		get_depr_schedule,
	)

	finance_book = get_card_finance_book(asset)
	finance_book_name = finance_book.finance_book if finance_book else None

	rows = get_depr_schedule(asset.name, "Active", finance_book_name)
	if not rows:
		rows = get_depr_schedule(asset.name, "Draft", finance_book_name)
	rows = rows or []
	if getattr(asset, "flags", None) is not None:
		asset.flags.asset_card_schedule_rows = rows
	return rows


def get_theoretical_schedule_rows(asset, as_on=None):
	as_on = getdate(as_on or today())
	start = get_depreciation_start_date(asset)
	months = get_useful_life_months(asset)
	monthly = get_monthly_depreciation_amount(asset)
	if not start or not months:
		return []

	precision = get_amount_precision(asset)
	cost = flt(asset.net_purchase_amount)
	rows = []
	for idx in range(1, months + 1):
		schedule_date = get_last_day(add_months(start, idx - 1))
		accumulated = flt(monthly * idx, precision)
		rows.append(
			{
				"idx": idx,
				"schedule_date": schedule_date,
				"depreciation_amount": monthly,
				"accumulated_depreciation_amount": accumulated,
				"book_value": flt(cost - accumulated, precision),
				"journal_entry": None,
				"period_status": get_schedule_period_status(schedule_date, as_on=as_on),
			}
		)
	return rows


def get_schedule_rows_with_status(asset, as_on=None):
	as_on = getdate(as_on or today())
	posted_rows = get_active_schedule_rows(asset)
	if posted_rows:
		precision = get_amount_precision(asset)
		cost = flt(asset.net_purchase_amount)
		return [
			{
				"idx": schedule_row.idx,
				"schedule_date": schedule_row.schedule_date,
				"depreciation_amount": schedule_row.depreciation_amount,
				"accumulated_depreciation_amount": flt(
					schedule_row.accumulated_depreciation_amount, precision
				),
				"book_value": flt(cost - flt(schedule_row.accumulated_depreciation_amount), precision),
				"journal_entry": schedule_row.journal_entry,
				"period_status": get_schedule_period_status(schedule_row.schedule_date, as_on=as_on),
			}
			for schedule_row in posted_rows
		]

	return get_theoretical_schedule_rows(asset, as_on=as_on)
