"""
slis_app/api/lab_head_dashboard.py

Same numbers as ra_target_dashboard.py, but the response is always limited to
the laboratory on the logged-in user's Employee record (Employee.custom_lab_name).
The lab is read on the server from the session user, never from the browser, so
a lab head cannot request another lab's data.
"""
import frappe

from slis_app.api.ra_target_dashboard import get_ra_target_dashboard


def _my_lab():
    emp = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user, "status": "Active"},
        ["employee_name", "custom_lab_name"],
        as_dict=True,
    )
    lab = ((emp.custom_lab_name if emp else None) or "").strip()
    return emp, lab


@frappe.whitelist()
def get_lab_head_dashboard(selected_year=None, selected_month=None):
    # Optionally also require a role, e.g.:
    # frappe.only_for(["Lab Head", "Senior Chemist", "System Manager"])
    emp, lab = _my_lab()
    if not lab:
        return {"error": "no_lab"}

    data = get_ra_target_dashboard(selected_year, selected_month)

    key = lab.lower()

    def mine(name):
        return (name or "").strip().lower() == key

    ras = [r for r in data["ras"] if mine(r["lab"])]
    missed = [m for m in data["missed"]["items"] if mine(m["lab"])]
    base = next((l for l in data["labs"] if mine(l["laboratory"])), None) or {
        "ras": 0, "monthly_capacity": 0, "pending": 0, "limit": 0, "limit_exceeded": False,
    }

    ft = sum(r["ft"] for r in ras)
    fc = sum(r["fc"] for r in ras)
    pt = sum(r["pt"] for r in ras)
    pc = sum(r["pc"] for r in ras)
    target, done = ft + pt, fc + pc

    return {
        "lab_name": lab,
        "head_name": emp.employee_name if emp else None,
        "period": data["period"],
        "lab": {
            "ras": len(ras),
            "ft": ft, "fc": fc, "pt": pt, "pc": pc,
            "target": target,
            "completed": done,
            "pct": round(done / target * 100, 1) if target else None,
            "f_pct": round(fc / ft * 100, 1) if ft else None,
            "p_pct": round(pc / pt * 100, 1) if pt else None,
            "monthly_capacity": base["monthly_capacity"],
            "limit": base["limit"],
            "pending": base["pending"],
            "limit_exceeded": base["limit_exceeded"],
        },
        "ras": ras,
        "missed": {"label": data["missed"]["label"], "items": missed},
    }