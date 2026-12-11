"""
slis_app/api/ra_target_dashboard.py

Data for the "RA Target Overview" Custom HTML Block (Senior Chemist workspace).
Counting rules are the same as the "RA target tracking" Script Report:
  * samples with is_master_sample / master_profile_sample are ignored
  * enable_profile_sample = profile sample, everything else = fertility
  * completed = status in QUALIFYING
  * credited RA = the single active (non-cancelled) ToDo assignee
  * completion date = first qualifying Workflow Action (own, then master),
    then completed_date. Samples with no assignee / several assignees / no date
    are not credited and are reported as "need review".
"""
from collections import Counter, defaultdict
from datetime import date

import frappe
from frappe.utils import add_months, cint, flt, get_first_day, get_last_day, getdate, today

DT = "Soil Sample Collection"
TARGET_DT = "Research Assistant Target Settings"
QUALIFYING = [
    "SC Verifying Results", "SC Verified Results", "AD Verifying Results",
    "AD Verified Results", "Ready to Publish", "Result Published", "completed",
]
LIMIT_MONTHS = 3  # lab limit = (sum of RA monthly totals) x 3


# ------------------------------------------------------------------ helpers

def _parse(value):
    text = str(value if value is not None else "").strip()
    return cint(flt(text)) if text else None


def _month_starts(start, end):
    out, m = [], get_first_day(start)
    while m <= end:
        out.append(m)
        m = add_months(m, 1)
    return out


def _setting_for(settings, month_start):
    month_end = get_last_day(month_start)
    ok = [
        s for s in settings
        if (not s.effective_from or getdate(s.effective_from) <= month_end)
        and (not s.effective_to or getdate(s.effective_to) >= month_start)
    ]
    if not ok:
        return None
    return max(ok, key=lambda s: getdate(s.effective_from or "1900-01-01"))


# ------------------------------------------------------------------ loading

def _load():
    samples = frappe.get_all(
        DT,
        fields=["name", "status", "parent_sample", "enable_profile_sample",
                "is_master_sample", "master_profile_sample", "completed_date"],
    )
    samples = [s for s in samples if not s.is_master_sample and not s.master_profile_sample]
    done = [s for s in samples if s.status in QUALIFYING]
    pending = [s for s in samples if s.status not in QUALIFYING]

    assign = defaultdict(set)
    names = [s.name for s in samples]
    for i in range(0, len(names), 1000):
        for t in frappe.get_all(
            "ToDo",
            filters={"reference_type": DT, "reference_name": ["in", names[i:i + 1000]],
                     "status": ["!=", "Cancelled"]},
            fields=["reference_name", "allocated_to"],
        ):
            assign[t.reference_name].add(t.allocated_to)

    keys = list({s.name for s in done} | {s.parent_sample for s in done if s.parent_sample})
    first_q = {}
    for i in range(0, len(keys), 1000):
        for w in frappe.get_all(
            "Workflow Action",
            filters={"reference_doctype": DT, "reference_name": ["in", keys[i:i + 1000]],
                     "workflow_state": ["in", QUALIFYING]},
            fields=["reference_name", "creation"],
            order_by="creation asc",
        ):
            first_q.setdefault(w.reference_name, w.creation)

    credited, review_count, no_target_hint = [], 0, set()
    for s in done:
        users = assign.get(s.name, set())
        if len(users) != 1:
            review_count += 1
            continue
        if s.name in first_q:
            d = getdate(first_q[s.name])
        elif s.parent_sample and s.parent_sample in first_q:
            d = getdate(first_q[s.parent_sample])
        elif s.completed_date:
            d = getdate(s.completed_date)
        else:
            review_count += 1
            continue
        credited.append({"user": next(iter(users)), "date": d,
                         "kind": "profile" if s.enable_profile_sample else "fertility"})

    pending_by_user = Counter()
    for s in pending:
        users = assign.get(s.name, set())
        if len(users) == 1:
            pending_by_user[next(iter(users))] += 1

    by_user = defaultdict(list)
    for s in frappe.get_all(
        TARGET_DT,
        filters={"active": 1},
        fields=["employee", "user_id", "laboratory", "effective_from", "effective_to",
                "monthly_fertility_target", "monthly_profile_target"],
    ):
        user = s.user_id or frappe.db.get_value("Employee", s.employee, "user_id")
        if user:
            by_user[user].append(s)

    emp = {}
    if by_user:
        for e in frappe.get_all(
            "Employee",
            filters={"user_id": ["in", list(by_user)]},
            fields=["user_id", "employee_name", "custom_lab_name"],
        ):
            emp[e.user_id] = e

    return {
        "credited": credited,
        "pending_by_user": pending_by_user,
        "by_user": by_user,
        "emp": emp,
        "review_count": review_count,
    }


def _lab_name(setting, employee):
    return (setting.laboratory if setting else None) or \
        (employee.custom_lab_name if employee else None) or "Unmapped"


def _summarise(ctx, start, end):
    """One row per RA with an active target setting in [start, end]."""
    counts = Counter()
    for c in ctx["credited"]:
        if start <= c["date"] <= end:
            counts[(c["user"], c["kind"])] += 1

    months = _month_starts(start, end)
    rows = {}
    for user, settings in ctx["by_user"].items():
        ft = pt = 0.0
        lab_setting, configured = None, False
        for mo in months:
            s = _setting_for(settings, mo)
            if not s:
                continue
            configured, lab_setting = True, s
            last = get_last_day(mo)
            frac = max((min(end, last) - max(start, mo)).days + 1, 0) / last.day
            ft += (_parse(s.monthly_fertility_target) or 0) * frac
            pt += (_parse(s.monthly_profile_target) or 0) * frac
        if not configured:
            continue
        e = ctx["emp"].get(user)
        ft, pt = round(ft), round(pt)
        fc, pc = counts[(user, "fertility")], counts[(user, "profile")]
        total_target, total_done = ft + pt, fc + pc
        rows[user] = {
            "user": user,
            "name": (e.employee_name if e else None) or user,
            "lab": _lab_name(lab_setting, e),
            "ft": ft, "fc": fc, "pt": pt, "pc": pc,
            "total_target": total_target,
            "total_done": total_done,
            "pct": round(total_done / total_target * 100, 1) if total_target else None,
            "f_pct": round(fc / ft * 100, 1) if ft else None,
            "p_pct": round(pc / pt * 100, 1) if pt else None,
        }
    return rows


# ------------------------------------------------------------------ API

@frappe.whitelist()
def get_ra_target_dashboard(selected_year=None, selected_month=None):
    # Add a role check here if only some roles should see this, e.g.
    # frappe.only_for(["Senior Chemist", "System Manager"])
    ctx = _load()
    now = getdate(today())

    fy = cint(selected_year) or (now.year if now.month >= 4 else now.year - 1)
    month = cint(selected_month)
    if month:
        year = fy if month >= 4 else fy + 1
        start = date(year, month, 1)
        end = get_last_day(start)
        label = start.strftime("%B %Y")
    else:
        start = date(fy, 4, 1)
        end = max(min(date(fy + 1, 3, 31), now), start)
        label = f"FY {fy}-{str(fy + 1)[-2:]} (to date)"

    rows = _summarise(ctx, start, end)

    # ---- labs: period target completion
    labs = {}

    def lab(name):
        return labs.setdefault(name, {
            "laboratory": name, "ras": 0, "target": 0, "completed": 0,
            "monthly_capacity": 0, "pending": 0,
        })

    for r in rows.values():
        l = lab(r["lab"])
        l["ras"] += 1
        l["target"] += r["total_target"]
        l["completed"] += r["total_done"]

    # ---- labs: limit (3 months of capacity vs pending workload)
    this_month = get_first_day(now)
    for user, settings in ctx["by_user"].items():
        s = _setting_for(settings, this_month)
        if not s:
            continue
        name = _lab_name(s, ctx["emp"].get(user))
        l = lab(name)
        l["monthly_capacity"] += (_parse(s.monthly_fertility_target) or 0) + \
            (_parse(s.monthly_profile_target) or 0)
        l["pending"] += ctx["pending_by_user"].get(user, 0)

    lab_list = []
    for l in labs.values():
        l["pct"] = round(l["completed"] / l["target"] * 100, 1) if l["target"] else None
        l["limit"] = l["monthly_capacity"] * LIMIT_MONTHS
        l["limit_exceeded"] = l["limit"] > 0 and l["pending"] > l["limit"]
        lab_list.append(l)
    lab_list.sort(key=lambda x: x["laboratory"])

    # ---- RAs who missed last month's target
    lm_start = get_first_day(add_months(now, -1))
    lm_end = get_last_day(lm_start)
    missed = []
    for r in _summarise(ctx, lm_start, lm_end).values():
        types = []
        if r["ft"] > 0 and r["fc"] < r["ft"]:
            types.append("fertility")
        if r["pt"] > 0 and r["pc"] < r["pt"]:
            types.append("profile")
        if types:
            missed.append({**r, "missed": types})
    missed.sort(key=lambda x: (x["pct"] if x["pct"] is not None else 0))

    total_target = sum(l["target"] for l in lab_list)
    total_done = sum(l["completed"] for l in lab_list)

    return {
        "period": {"label": label, "start": str(start), "end": str(end)},
        "ras": sorted(rows.values(), key=lambda r: (r["lab"], r["name"])),
        "labs": lab_list,
        "totals": {
            "target": total_target,
            "completed": total_done,
            "pct": round(total_done / total_target * 100, 1) if total_target else None,
        },
        "missed": {"label": lm_start.strftime("%B %Y"), "items": missed},
        "review_count": ctx["review_count"],
    }