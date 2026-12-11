import json

import frappe

DONE = (
    "SC Verifying Results", "SC Verified Results", "AD Verifying Results",
    "AD Verified Results", "Ready to Publish", "Result Published", "completed",
)


def stamp_completed_date(doc, method=None):
    """Set completed_date the first time a sample reaches a completed status."""
    if doc.status in DONE and not doc.completed_date:
        today = frappe.utils.today()
        frappe.db.set_value("Soil Sample Collection", doc.name, "completed_date", today,
                            update_modified=False)
        doc.completed_date = today


def backfill_completed_dates():
    """One-time: fill completed_date for old samples (Version log, else modified date)."""
    samples = frappe.get_all(
        "Soil Sample Collection",
        filters={"status": ["in", list(DONE)], "completed_date": ["is", "not set"]},
        fields=["name", "modified"],
    )
    for s in samples:
        found = None
        versions = frappe.get_all(
            "Version",
            filters={"ref_doctype": "Soil Sample Collection", "docname": s.name},
            fields=["data", "creation"], order_by="creation asc",
        )
        for v in versions:
            try:
                changed = (json.loads(v.data) or {}).get("changed") or []
            except Exception:
                continue
            for ch in changed:
                if ch and ch[0] == "status" and len(ch) > 2 and ch[2] in DONE:
                    found = v.creation.date()
                    break
            if found:
                break
        frappe.db.set_value("Soil Sample Collection", s.name, "completed_date",
                            found or s.modified.date(), update_modified=False)
    frappe.db.commit()
    return len(samples)
