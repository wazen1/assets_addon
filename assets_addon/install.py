# Copyright (c) 2026, erp16 and contributors
# For license information, please see license.txt

import frappe
from frappe import _


REPORT_NAME = "Asset Card"
REPORT_LABEL = _("Asset Card")
WORKSPACE_NAME = "Assets"
ADDON_WORKSPACE = "Assets add-on"


def after_install():
	sync_assets_integration()


def after_migrate():
	sync_assets_integration()


def sync_assets_integration():
	hide_addon_workspace()
	link_report_to_assets_workspace()


def hide_addon_workspace():
	if not frappe.db.exists("Workspace", ADDON_WORKSPACE):
		return
	frappe.db.set_value("Workspace", ADDON_WORKSPACE, "is_hidden", 1, update_modified=False)


def link_report_to_assets_workspace():
	if not frappe.db.exists("Report", REPORT_NAME):
		return
	if not frappe.db.exists("Workspace", WORKSPACE_NAME):
		return

	frappe.db.set_value("Report", REPORT_NAME, "ref_doctype", "Asset", update_modified=False)

	if not _workspace_has_report_link(WORKSPACE_NAME):
		ws = frappe.get_doc("Workspace", WORKSPACE_NAME)
		reports_card = _find_reports_card_break(ws)
		if reports_card:
			reports_card.link_count = (reports_card.link_count or 0) + 1

		ws.append(
			"links",
			{
				"type": "Link",
				"label": REPORT_LABEL,
				"link_type": "Report",
				"link_to": REPORT_NAME,
				"is_query_report": 1,
			},
		)
		ws.flags.ignore_links = True
		ws.save(ignore_permissions=True)

	_add_assets_module_sidebar_link()


def _workspace_has_report_link(workspace_name):
	if not frappe.db.exists("Workspace", workspace_name):
		return False
	links = frappe.get_all(
		"Workspace Link",
		filters={"parent": workspace_name, "link_type": "Report", "link_to": REPORT_NAME},
		limit=1,
	)
	return bool(links)


def _find_reports_card_break(ws):
	for row in ws.links:
		if row.type == "Card Break" and row.label in ("Asset Reports", frappe._("Asset Reports")):
			return row
	return None


def _add_assets_module_sidebar_link():
	from frappe.desk.doctype.custom_sidebar.custom_sidebar import add_site_sidebar_item

	add_site_sidebar_item(
		"Assets",
		{
			"type": "Link",
			"label": REPORT_LABEL,
			"link_type": "Report",
			"link_to": REPORT_NAME,
			"child": 1,
			"collapsible": 1,
			"indent": 0,
			"keep_closed": 0,
			"open_in_new_tab": 0,
			"show_arrow": 0,
		},
	)