# Copyright (c) 2026, erp16 and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import add_months, flt, get_last_day, getdate


COMPANY = "Aljedar"
COST_CENTER = "Main - A"
ACCUM = "Accumulated Depreciation - A"
DEPR = "Depreciation - A"
CWIP = "CWIP Account - A"


def seed():
	frappe.flags.ignore_permissions = True
	ensure_item_groups()
	ensure_locations()
	ensure_categories()
	ensure_items()
	created = ensure_assets()
	frappe.db.commit()
	return created


def ensure_item_groups():
	for name in ("السيارات", "الآلات والمعدات", "الأثاث", "الحواسيب"):
		if frappe.db.exists("Item Group", name):
			continue
		doc = frappe.get_doc(
			{
				"doctype": "Item Group",
				"item_group_name": name,
				"parent_item_group": "All Item Groups",
				"is_group": 0,
			}
		)
		doc.insert(ignore_permissions=True)


def ensure_locations():
	hq = ensure_location("المركز الرئيسي", is_group=1)
	for child in (
		"موقف السيارات",
		"المبنى الرئيسي",
		"إدارة الخدمات",
		"غرفة الخوادم",
		"غرفة المولدات",
	):
		ensure_location(child, parent=hq)


def ensure_location(name, parent=None, is_group=0):
	if frappe.db.exists("Location", name):
		return name
	doc = frappe.get_doc(
		{
			"doctype": "Location",
			"location_name": name,
			"is_group": is_group,
			"parent_location": parent,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def ensure_categories():
	for category, fixed_account in (
		("سيارات", "Capital Equipment - A"),
		("مصاعد", "Plants and Machineries - A"),
		("أثاث", "Furniture and Fixtures - A"),
		("حواسيب", "Electronic Equipment - A"),
		("مولدات", "Plants and Machineries - A"),
	):
		accounts = {
			"company_name": COMPANY,
			"fixed_asset_account": fixed_account,
			"accumulated_depreciation_account": ACCUM,
			"depreciation_expense_account": DEPR,
			"capital_work_in_progress_account": CWIP,
		}
		if frappe.db.exists("Asset Category", category):
			doc = frappe.get_doc("Asset Category", category)
			if not any(row.company_name == COMPANY for row in doc.accounts):
				doc.append("accounts", accounts)
				doc.save(ignore_permissions=True)
			continue
		doc = frappe.get_doc(
			{
				"doctype": "Asset Category",
				"asset_category_name": category,
				"enable_cwip_accounting": 0,
				"accounts": [accounts],
			}
		)
		doc.insert(ignore_permissions=True)


def ensure_items():
	for item in (
		{
			"item_code": "VEH-TOYOTA-COROLLA",
			"item_name": "سيارة تويوتا كورولا",
			"item_group": "السيارات",
			"asset_category": "سيارات",
		},
		{
			"item_code": "MCH-ELEVATOR-PASS",
			"item_name": "مصعد ركاب",
			"item_group": "الآلات والمعدات",
			"asset_category": "مصاعد",
		},
		{
			"item_code": "FUR-OFFICE-SET",
			"item_name": "طقم أثاث مكتبي",
			"item_group": "الأثاث",
			"asset_category": "أثاث",
		},
		{
			"item_code": "IT-DELL-SERVER",
			"item_name": "خادم Dell PowerEdge",
			"item_group": "الحواسيب",
			"asset_category": "حواسيب",
		},
		{
			"item_code": "MCH-GENERATOR-150",
			"item_name": "مولد كهرباء 150 ك.ف.أ",
			"item_group": "الآلات والمعدات",
			"asset_category": "مولدات",
		},
	):
		if frappe.db.exists("Item", item["item_code"]):
			continue
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": item["item_code"],
				"item_name": item["item_name"],
				"item_group": item["item_group"],
				"stock_uom": "Nos",
				"is_stock_item": 0,
				"is_fixed_asset": 1,
				"auto_create_assets": 0,
				"asset_category": item["asset_category"],
			}
		).insert(ignore_permissions=True)


def ensure_assets():
	specs = (
		{
			"asset_name": "سيارة تويوتا كورولا 2025",
			"item_code": "VEH-TOYOTA-COROLLA",
			"location": "موقف السيارات",
			"purchase_date": "2025-09-05",
			"available_for_use_date": "2025-09-05",
			"net_purchase_amount": 72000,
			"months": 60,
			"salvage": 0,
			"method": "Straight Line",
		},
		{
			"asset_name": "مصعد ركاب – المبنى الرئيسي",
			"item_code": "MCH-ELEVATOR-PASS",
			"location": "المبنى الرئيسي",
			"purchase_date": "2024-03-01",
			"available_for_use_date": "2024-03-01",
			"net_purchase_amount": 120000,
			"months": 80,
			"salvage": 0,
			"method": "Straight Line",
		},
		{
			"asset_name": "طقم أثاث مكتبي – إدارة الخدمات",
			"item_code": "FUR-OFFICE-SET",
			"location": "إدارة الخدمات",
			"purchase_date": "2023-01-15",
			"available_for_use_date": "2023-01-15",
			"net_purchase_amount": 18000,
			"months": 120,
			"salvage": 0,
			"method": "Straight Line",
		},
		{
			"asset_name": "خادم Dell PowerEdge",
			"item_code": "IT-DELL-SERVER",
			"location": "غرفة الخوادم",
			"purchase_date": "2025-01-10",
			"available_for_use_date": "2025-01-10",
			"net_purchase_amount": 25000,
			"months": 48,
			"salvage": 0,
			"method": "Straight Line",
		},
		{
			"asset_name": "مولد كهرباء 150 ك.ف.أ",
			"item_code": "MCH-GENERATOR-150",
			"location": "غرفة المولدات",
			"purchase_date": "2022-06-20",
			"available_for_use_date": "2022-06-20",
			"net_purchase_amount": 45000,
			"months": 96,
			"salvage": 5000,
			"method": "Straight Line",
			"opening_months": 54,
		},
	)

	created = []
	for spec in specs:
		existing = frappe.db.exists("Asset", {"asset_name": spec["asset_name"], "company": COMPANY})
		if existing:
			created.append({"name": existing, "asset_name": spec["asset_name"], "status": "exists"})
			continue
		created.append(create_depreciating_asset(spec))
	return created


def create_depreciating_asset(spec):
	opening_months = spec.get("opening_months") or 0
	monthly = flt((spec["net_purchase_amount"] - spec["salvage"]) / spec["months"], 2)
	opening_accum = flt(monthly * opening_months, 2) if opening_months else 0
	start = get_last_day(add_months(spec["available_for_use_date"], opening_months))

	asset = frappe.get_doc(
		{
			"doctype": "Asset",
			"naming_series": "ACC-ASS-.YYYY.-",
			"asset_name": spec["asset_name"],
			"item_code": spec["item_code"],
			"company": COMPANY,
			"location": spec["location"],
			"asset_owner": "Company",
			"asset_owner_company": COMPANY,
			"asset_type": "Existing Asset",
			"calculate_depreciation": 1,
			"purchase_date": spec["purchase_date"],
			"available_for_use_date": spec["available_for_use_date"],
			"net_purchase_amount": spec["net_purchase_amount"],
			"purchase_amount": spec["net_purchase_amount"],
			"asset_quantity": 1,
			"cost_center": COST_CENTER,
			"opening_accumulated_depreciation": opening_accum,
			"opening_number_of_booked_depreciations": opening_months,
		}
	)
	asset.append(
		"finance_books",
		{
			"depreciation_method": spec["method"],
			"frequency_of_depreciation": 1,
			"total_number_of_depreciations": spec["months"],
			"expected_value_after_useful_life": spec["salvage"],
			"depreciation_start_date": start,
		},
	)
	asset.insert(ignore_permissions=True)
	asset.submit()
	return {
		"name": asset.name,
		"asset_name": asset.asset_name,
		"status": asset.status,
		"monthly": monthly,
		"opening_accumulated_depreciation": opening_accum,
	}
