// Client script for the "Monthly Target" doctype
// Location: apps/slis_app/slis_app/<module>/doctype/monthly_target/monthly_target.js
// (If you also have a "Client Script" record for Monthly Target in Desk, disable it.)

function mt_table_field(frm) {
    const df = (frm.meta.fields || []).find(
        (f) => f.fieldtype === "Table" && f.options === "Lab Target"
    );
    return df ? df.fieldname : null;
}

function mt_calculate(frm) {
    const per_ra = cint(frm.doc.profile_sample_count) + cint(frm.doc.other_sample_count);
    if (cint(frm.doc.test_per_ra) !== per_ra) {
        frm.set_value("test_per_ra", per_ra);
    }
    const table = mt_table_field(frm);
    (frm.doc[table] || []).forEach((row) => {
        const target = per_ra * cint(row.ra_count);
        if (cint(row.monthly_target) !== target) {
            frappe.model.set_value(row.doctype, row.name, "monthly_target", target);
        }
    });
}

frappe.ui.form.on("Monthly Target", {
    refresh(frm) {
        frm.add_custom_button(__("Calculate Target"), () => {
            mt_calculate(frm);
            frm.dirty();
            frappe.show_alert({ message: __("Targets calculated. Save to apply."), indicator: "green" });
        });
    },
    profile_sample_count(frm) { mt_calculate(frm); },
    other_sample_count(frm) { mt_calculate(frm); },
    before_save(frm) { mt_calculate(frm); },
});

frappe.ui.form.on("Lab Target", {
    ra_count(frm) { mt_calculate(frm); },
});