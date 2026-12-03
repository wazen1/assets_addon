# Copyright (c) 2026, erp16 and contributors
# For license information, please see license.txt

from frappe.tests import UnitTestCase
from frappe.utils import flt, getdate

from assets_addon.asset_card import (
	get_annual_depreciation_rate,
	get_expected_end_date,
	get_monthly_depreciation_amount,
	get_remaining_months,
	get_schedule_period_status,
	get_theoretical_schedule_rows,
	get_useful_life_months,
)


class DummyAsset(dict):
	def __getattr__(self, key):
		try:
			return self[key]
		except KeyError as exc:
			raise AttributeError(key) from exc

	def is_new(self):
		return True


class TestAssetCardHelpers(UnitTestCase):
	def setUp(self):
		self.asset = DummyAsset(
			finance_books=[
				DummyAsset(
					depreciation_start_date="2025-09-30",
					total_number_of_depreciations=60,
					frequency_of_depreciation=1,
					expected_value_after_useful_life=0,
					depreciation_method="Straight Line",
					rate_of_depreciation=0,
					finance_book=None,
				)
			],
			available_for_use_date="2025-09-05",
			purchase_date="2025-09-05",
			net_purchase_amount=72000,
			opening_accumulated_depreciation=0,
			calculate_depreciation=1,
			docstatus=0,
			status="Draft",
			is_fully_depreciated=0,
			total_asset_cost=0,
			name=None,
			flags={},
		)

	def test_straight_line_card_matches_excel_example(self):
		self.assertEqual(get_useful_life_months(self.asset), 60)
		self.assertEqual(flt(get_monthly_depreciation_amount(self.asset), 2), 1200)
		self.assertEqual(flt(get_annual_depreciation_rate(self.asset), 2), 20)
		self.assertEqual(getdate(get_expected_end_date(self.asset)), getdate("2030-08-31"))
		self.assertEqual(get_remaining_months(self.asset, as_on="2026-11-15"), 46)

	def test_schedule_period_status(self):
		self.assertEqual(get_schedule_period_status("2026-10-31", as_on="2026-11-15"), "Past")
		self.assertEqual(get_schedule_period_status("2026-11-30", as_on="2026-11-15"), "Current Month")
		self.assertEqual(get_schedule_period_status("2026-12-31", as_on="2026-11-15"), "Upcoming")

	def test_theoretical_schedule_has_sixty_months(self):
		rows = get_theoretical_schedule_rows(self.asset, as_on="2026-11-15")
		self.assertEqual(len(rows), 60)
		self.assertEqual(getdate(rows[0]["schedule_date"]), getdate("2025-09-30"))
		self.assertEqual(getdate(rows[-1]["schedule_date"]), getdate("2030-08-31"))
		self.assertEqual(rows[14]["period_status"], "Current Month")
