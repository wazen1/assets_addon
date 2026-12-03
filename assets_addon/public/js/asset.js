frappe.ui.form.on("Asset", {
	refresh(frm) {
		if (!frm.doc.name || frm.is_new()) {
			return;
		}

		frm.add_custom_button(__("Asset Card"), () => {
			frappe.set_route("query-report", "Asset Card", { asset: frm.doc.name });
		});
	},
});
