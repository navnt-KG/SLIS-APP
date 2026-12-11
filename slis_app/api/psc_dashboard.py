# ======================================================
# PSC DASHBOARD API  (Principal overview + RA Target overview)
# apps/slis_app/slis_app/api/psc_dashboard.py
# ======================================================
import calendar

import frappe
from frappe import _
from frappe.utils import (
    add_days, add_months, cint, flt, get_first_day, get_last_day, getdate, today,
)

from slis_app.api.target_utils import get_monthly_target_summary

# Same "completed" definition as SC Home
DONE_STATUSES = (
    "SC Verifying Results",
    "SC Verified Results",
    "AD Verifying Results",
    "AD Verified Results",
    "Ready to Publish",
    "Result Published",
)
EXCLUDED_PENDING = DONE_STATUSES + ("Cancelled",)

# Same master / master-profile exclusion as SC Home (alias: ssc)
MASTER_EXCL = """
    AND (
        (COALESCE(ssc.is_master_sample, 0) != 1 AND COALESCE(ssc.master_profile_sample, 0) != 1)
        OR COALESCE(ssc.number_of_samples, 1) <= 1
    )
"""

# Field-name guesses. The first one that exists on Soil Sample Collection is used.
SCHEME_FIELD_CANDIDATES = ["scheme", "scheme_name", "custom_scheme", "project_scheme"]
SCHEME_FALLBACK_CANDIDATES = ["project"]  # only used if nothing scheme-like is found

# Set this explicitly to the fieldname on Soil Sample Collection that holds the scheme,
# e.g. "custom_scheme_name". If None, the code auto-detects it (by fieldname, then by label).
SCHEME_FIELD = None
REVENUE_FIELD_CANDIDATES = [
    "total_amount", "amount", "test_fee", "total_fee", "grand_total", "fee_amount", "payment_amount",
]

# Fieldname on Employee that stores the laboratory. Set this explicitly if you know it,
# e.g. "custom_lab_name". If None, the first matching candidate below is used.
EMPLOYEE_LAB_FIELD = None
EMPLOYEE_LAB_FIELD_CANDIDATES = [
    "custom_lab_name",  # used by SC Home
    "laboratory", "lab", "lab_name", "soil_laboratory",
    "custom_laboratory", "custom_lab", "custom_soil_laboratory",
]

LAB_EXPR = "COALESCE(NULLIF(ssc.lab_name, ''), ssc.target_lab)"


# ======================================================
# SHARED HELPERS
# ======================================================
def build_date_range(selected_year, selected_month=None):
    """
    Returns (start, end) as 'YYYY-MM-DD' strings for a fiscal year (Apr-Mar).
    selected_year  = year in which the FY starts (2026 -> FY 2026-27).
    selected_month = calendar month number (1-12) or empty / "All Months".
    """
    year = int(selected_year)

    if selected_month and str(selected_month) not in ("", "All Months", "None"):
        month = int(selected_month)
        cal_year = year if month >= 4 else year + 1  # Apr-Dec: start year, Jan-Mar: next year
        first = getdate(f"{cal_year}-{month:02d}-01")
        return str(first), str(get_last_day(first))

    return f"{year}-04-01", f"{year + 1}-03-31"


def _ssc_field(candidates):
    meta = frappe.get_meta("Soil Sample Collection")
    for f in candidates:
        if meta.has_field(f):
            return f
    return None


def _find_scheme_field():
    """
    Finds the scheme field on Soil Sample Collection.
    Order: explicit SCHEME_FIELD -> known names -> any field whose fieldname/label
    contains 'scheme' -> fallback names (e.g. 'project').
    """
    meta = frappe.get_meta("Soil Sample Collection")

    if SCHEME_FIELD:
        return SCHEME_FIELD if meta.has_field(SCHEME_FIELD) else None

    for f in SCHEME_FIELD_CANDIDATES:
        if meta.has_field(f):
            return f

    for df in meta.fields:
        if df.fieldtype in ("Link", "Data", "Select", "Small Text", "Read Only", "Dynamic Link") and (
            "scheme" in (df.fieldname or "").lower() or "scheme" in (df.label or "").lower()
        ):
            return df.fieldname

    for f in SCHEME_FALLBACK_CANDIDATES:
        if meta.has_field(f):
            return f

    return None


def _ph(n):
    return ", ".join(["%s"] * n)


# ======================================================
# PRINCIPAL DASHBOARD API
# ======================================================
def _principal_lab_summary(start, end_excl, lab=None):
    """
    Per-lab counts (assigned_to_lab_date is the 'received by lab' date).
      prev_balance : received before the period and still not completed/cancelled
      received     : received within the period (excluding cancelled)
      completed    : completed within the period
      pending      : not completed/cancelled and received up to the end of the period
    """
    lab_clause = f"AND {LAB_EXPR} = %s" if lab else ""
    params = (
        [start] + list(EXCLUDED_PENDING)
        + [start, end_excl]
        + [start, end_excl] + list(DONE_STATUSES)
        + [end_excl] + list(EXCLUDED_PENDING)
    )
    if lab:
        params.append(lab)

    rows = frappe.db.sql(
        f"""
        SELECT {LAB_EXPR} AS lab,
          SUM(CASE WHEN ssc.assigned_to_lab_date < %s
                    AND ssc.status NOT IN ({_ph(len(EXCLUDED_PENDING))}) THEN 1 ELSE 0 END) AS prev_balance,
          SUM(CASE WHEN ssc.assigned_to_lab_date >= %s AND ssc.assigned_to_lab_date < %s
                    AND ssc.status != 'Cancelled' THEN 1 ELSE 0 END) AS received,
          SUM(CASE WHEN ssc.assigned_to_lab_date >= %s AND ssc.assigned_to_lab_date < %s
                    AND ssc.status IN ({_ph(len(DONE_STATUSES))}) THEN 1 ELSE 0 END) AS completed,
          SUM(CASE WHEN ssc.assigned_to_lab_date < %s
                    AND ssc.status NOT IN ({_ph(len(EXCLUDED_PENDING))}) THEN 1 ELSE 0 END) AS pending
        FROM `tabSoil Sample Collection` ssc
        WHERE ssc.assigned_to_lab_date IS NOT NULL
          {MASTER_EXCL}
          {lab_clause}
        GROUP BY lab
        """,
        params,
        as_dict=True,
    )
    return {
        r.lab: {
            "prev_balance": cint(r.prev_balance),
            "received": cint(r.received),
            "completed": cint(r.completed),
            "pending": cint(r.pending),
        }
        for r in rows if r.lab
    }


def _principal_scheme_summary(scheme_field, start, end_excl, lab=None):
    if not scheme_field:
        return []

    lab_clause = f"AND {LAB_EXPR} = %s" if lab else ""
    params = (
        [start, end_excl]
        + [start, end_excl] + list(DONE_STATUSES)
        + [end_excl] + list(EXCLUDED_PENDING)
    )
    if lab:
        params.append(lab)

    rows = frappe.db.sql(
        f"""
        SELECT {LAB_EXPR} AS lab,
               IFNULL(NULLIF(ssc.`{scheme_field}`, ''), 'Not Specified') AS scheme,
          SUM(CASE WHEN ssc.assigned_to_lab_date >= %s AND ssc.assigned_to_lab_date < %s
                    AND ssc.status != 'Cancelled' THEN 1 ELSE 0 END) AS received,
          SUM(CASE WHEN ssc.assigned_to_lab_date >= %s AND ssc.assigned_to_lab_date < %s
                    AND ssc.status IN ({_ph(len(DONE_STATUSES))}) THEN 1 ELSE 0 END) AS completed,
          SUM(CASE WHEN ssc.assigned_to_lab_date < %s
                    AND ssc.status NOT IN ({_ph(len(EXCLUDED_PENDING))}) THEN 1 ELSE 0 END) AS pending
        FROM `tabSoil Sample Collection` ssc
        WHERE ssc.assigned_to_lab_date IS NOT NULL
          {MASTER_EXCL}
          {lab_clause}
        GROUP BY lab, scheme
        ORDER BY lab, scheme
        """,
        params,
        as_dict=True,
    )
    out = []
    for r in rows:
        if not r.lab:
            continue
        received, completed, pending = cint(r.received), cint(r.completed), cint(r.pending)
        if received or completed or pending:
            out.append({
                "laboratory": r.lab, "scheme_name": r.scheme,
                "received": received, "completed": completed, "pending": pending,
            })
    return out


def _principal_designation_summary(lab=None):
    """Active employees grouped by designation, optionally limited to one laboratory."""
    params = []
    lab_clause = ""

    if lab:
        meta = frappe.get_meta("Employee")
        field = EMPLOYEE_LAB_FIELD
        if not field:
            field = next((f for f in EMPLOYEE_LAB_FIELD_CANDIDATES if meta.has_field(f)), None)

        if field:
            lab_clause = f"AND `{field}` = %s"
            params.append(lab)
        else:
            frappe.log_error(
                "Employee has no laboratory field. Set EMPLOYEE_LAB_FIELD in psc_dashboard.py.",
                "PSC Dashboard: designation lab filter",
            )

    rows = frappe.db.sql(
        f"""
        SELECT IFNULL(NULLIF(designation, ''), 'Not Set') AS desig, COUNT(*) AS cnt
        FROM `tabEmployee`
        WHERE status = 'Active'
          {lab_clause}
        GROUP BY desig
        ORDER BY cnt DESC, desig
        """,
        params,
        as_dict=True,
    )
    return [{"designation": r.desig, "employee_count": cint(r.cnt)} for r in rows]


def _principal_revenue(selected_year, lab=None):
    """Annual (full financial year) non-tax revenue: sum of the fee/amount field on samples."""
    field = _ssc_field(REVENUE_FIELD_CANDIDATES)
    if not field:
        return 0.0

    fy_start, fy_end_excl = f"{int(selected_year)}-04-01", f"{int(selected_year) + 1}-04-01"
    lab_clause = f"AND {LAB_EXPR} = %s" if lab else ""
    params = [fy_start, fy_end_excl]
    if lab:
        params.append(lab)

    # Revenue is intentionally NOT filtered by MASTER_EXCL (same as SC Home's revenue query)
    row = frappe.db.sql(
        f"""
        SELECT SUM(IFNULL(ssc.`{field}`, 0))
        FROM `tabSoil Sample Collection` ssc
        WHERE ssc.assigned_to_lab_date >= %s AND ssc.assigned_to_lab_date < %s
          AND ssc.status != 'Cancelled'
          {lab_clause}
        """,
        params,
    )
    return flt(row[0][0]) if row and row[0] else 0.0


@frappe.whitelist()
def get_principal_dashboard_data(selected_year=None, selected_month=None, selected_lab=None):
    if not selected_year:
        return {"error": "no_year"}

    has_lab = bool(selected_lab and selected_lab not in ("", "All Labs"))
    lab = selected_lab if has_lab else None

    start, end = build_date_range(selected_year, selected_month)
    end_excl = str(add_days(getdate(end), 1))  # exclusive upper bound, safe for Date and Datetime

    all_labs = sorted(frappe.get_all("Soil Laboratory", pluck="name"))

    by_lab = _principal_lab_summary(start, end_excl, lab)
    lab_names = [lab] if has_lab else sorted(set(all_labs) | set(by_lab))

    lab_summary = []
    for name in lab_names:
        c = by_lab.get(name, {"prev_balance": 0, "received": 0, "completed": 0, "pending": 0})
        lab_summary.append({"laboratory": name, **c})

    prev_total = sum(r["prev_balance"] for r in lab_summary)
    received_total = sum(r["received"] for r in lab_summary)

    scheme_field = _find_scheme_field()
    scheme_rows = _principal_scheme_summary(scheme_field, start, end_excl, lab)
    scheme_note = ""
    if not scheme_field:
        scheme_note = (
            "No scheme field found on Soil Sample Collection. "
            "Set SCHEME_FIELD in psc_dashboard.py to the correct fieldname."
        )
        frappe.log_error(scheme_note, "PSC Dashboard: scheme breakdown")

    return {
        "all_labs": all_labs,
        "cards": {
            "prev_year_balance": prev_total,
            "received_period": received_total,
            "cumulative_total": prev_total + received_total,
            "completed_tests": sum(r["completed"] for r in lab_summary),
            "pending_tests": sum(r["pending"] for r in lab_summary),
            "annual_non_tax_revenue": _principal_revenue(selected_year, lab),
        },
        "lab_summary": lab_summary,
        "designation_summary": _principal_designation_summary(lab),
        "scheme_summary": scheme_rows,
        "scheme_field": scheme_field,
        "scheme_note": scheme_note,
    }


# ======================================================
# RA TARGET OVERVIEW API
# ======================================================
def _ra_done_counts(start, end):
    """
    {(user_id, is_profile): completed samples} for the date range.

    The RA of a sample is whoever it was assigned to with ERPNext's built-in
    "Assign To" tool. Every assignment is stored as a ToDo (allocated_to = user),
    so we join Soil Sample Collection to ToDo. Cancelled (removed) assignments are ignored.
    """
    has_profile = frappe.get_meta("Soil Sample Collection").has_field("master_profile_sample")
    profile_expr = "IF(IFNULL(ssc.master_profile_sample, 0) = 1, 1, 0)" if has_profile else "0"

    rows = frappe.db.sql(
        f"""
        SELECT td.allocated_to AS ra, {profile_expr} AS is_profile,
               COUNT(DISTINCT ssc.name) AS cnt
        FROM `tabSoil Sample Collection` ssc
        INNER JOIN `tabToDo` td
                ON td.reference_type = 'Soil Sample Collection'
               AND td.reference_name = ssc.name
               AND td.status != 'Cancelled'
        WHERE ssc.docstatus < 2
          AND ssc.status IN ({_ph(len(DONE_STATUSES))})
          AND COALESCE(ssc.completed_date, ssc.assigned_to_lab_date) BETWEEN %s AND %s
          AND IFNULL(td.allocated_to, '') != ''
          {MASTER_EXCL}
        GROUP BY td.allocated_to, is_profile
        """,
        list(DONE_STATUSES) + [start, end],
        as_dict=True,
    )
    return {(r.ra, cint(r.is_profile)): cint(r.cnt) for r in rows}


def _lab_done_counts(start, end):
    rows = frappe.db.sql(
        f"""
        SELECT COALESCE(NULLIF(ssc.lab_name, ''), NULLIF(ssc.target_lab, ''), ras.laboratory) AS lab,
               COUNT(DISTINCT ssc.name) AS cnt
        FROM `tabSoil Sample Collection` ssc
        LEFT JOIN `tabToDo` td
               ON td.reference_type = 'Soil Sample Collection'
              AND td.reference_name = ssc.name
              AND td.status != 'Cancelled'
        LEFT JOIN `tabEmployee` emp ON emp.user_id = td.allocated_to
        LEFT JOIN `tabResearch Assistant Target Settings` ras
               ON ras.employee = emp.name AND ras.active = 1
        WHERE ssc.status IN ({_ph(len(DONE_STATUSES))})
          AND COALESCE(ssc.completed_date, ssc.assigned_to_lab_date) BETWEEN %s AND %s
          {MASTER_EXCL}
        GROUP BY lab
        """,
        list(DONE_STATUSES) + [start, end],
        as_dict=True,
    )
    return {r.lab: cint(r.cnt) for r in rows if r.lab}


def _lab_pending_counts():
    rows = frappe.db.sql(
        f"""
        SELECT {LAB_EXPR} AS lab, COUNT(*) AS cnt
        FROM `tabSoil Sample Collection` ssc
        WHERE ssc.status NOT IN ({_ph(len(EXCLUDED_PENDING))})
          {MASTER_EXCL}
        GROUP BY lab
        """,
        list(EXCLUDED_PENDING),
        as_dict=True,
    )
    return {r.lab: cint(r.cnt) for r in rows if r.lab}


@frappe.whitelist()
def get_ra_target_data(selected_year=None, selected_month=None, selected_lab=None):
    if not selected_year:
        return {"error": "no_year"}

    has_month = bool(selected_month and selected_month not in ("", "All Months", "None"))
    has_lab = bool(selected_lab and selected_lab not in ("", "All Labs"))

    start, end = build_date_range(selected_year, selected_month)
    fy_label = f"{int(selected_year)}-{str(int(selected_year) + 1)[-2:]}"
    month_name = calendar.month_name[int(selected_month)] if has_month else None
    months_factor = 1 if has_month else 12
    notices = []

    ssc_meta = frappe.get_meta("Soil Sample Collection")
    if not ssc_meta.has_field("master_profile_sample"):
        notices.append("Field 'master_profile_sample' not found, so every sample is counted as Fertility.")
    if not frappe.db.exists("ToDo", {"reference_type": "Soil Sample Collection", "status": ["!=", "Cancelled"]}):
        notices.append(
            "No Soil Sample Collection has been assigned to an RA yet "
            "(use Assign To on the samples), so RA completed counts show 0."
        )

    # ---------------- Targets from the Monthly Target of this FY ----------------
    mt = get_monthly_target_summary(selected_year)
    if mt:
        lab_monthly = {lab: v["monthly_target"] for lab, v in mt["labs"].items()}
    else:
        lab_monthly = {}
        notices.append(f"No Monthly Target found for FY {fy_label}. Create one in the Monthly Target list.")
    lab_targets = {lab: t * months_factor for lab, t in lab_monthly.items()}

    lab_done = _lab_done_counts(start, end)
    lab_pending = _lab_pending_counts()

    # ---------------- Lab-level: target completion and limit ----------------
    labs = [selected_lab] if has_lab else sorted(set(lab_targets) | set(lab_done))
    lab_list, total_target, total_done = [], 0, 0
    for lab in labs:
        tgt = lab_targets.get(lab, 0)
        done = lab_done.get(lab, 0)
        total_target += tgt
        total_done += done
        pct = round(done * 100 / tgt) if tgt else 0
        lab_list.append({"label": lab, "value": f"{pct}% ({done}/{tgt})"})

    lab_percent = round(total_done * 100 / total_target) if total_target else 0

    limit_list, over = [], 0
    for lab in labs:
        capacity = lab_monthly.get(lab, 0) * 3  # three months of the lab's monthly target
        pending = lab_pending.get(lab, 0)
        is_over = capacity > 0 and pending > capacity
        over += 1 if is_over else 0
        limit_list.append({
            "label": lab,
            "value": f"{'Over' if is_over else 'OK'} ({pending}/{capacity})",
        })
    limit_value = "-" if not labs else ("Over Limit" if over else "Within Limit")

    # ---------------- RA-level cards ----------------
    ra_filters = {"active": 1}
    if has_lab:
        ra_filters["laboratory"] = selected_lab
    ra_settings = frappe.get_all(
        "Research Assistant Target Settings",
        filters=ra_filters,
        fields=["employee", "user_id", "laboratory", "effective_from", "effective_to",
                "monthly_fertility_target", "monthly_profile_target"],
    )

    period_start, period_end = getdate(start), getdate(end)
    ra_settings = [
        r for r in ra_settings
        if (not r.effective_from or getdate(r.effective_from) <= period_end)
        and (not r.effective_to or getdate(r.effective_to) >= period_start)
    ]
    if not ra_settings:
        notices.append("No active Research Assistant Target Settings found for this selection.")

    emp_info = {
        e.name: e
        for e in frappe.get_all(
            "Employee",
            filters={"name": ["in", [r.employee for r in ra_settings if r.employee] or [""]]},
            fields=["name", "employee_name", "user_id"],
        )
    }

    done_now = _ra_done_counts(start, end)

    # Previous calendar month, for "missed last month's target"
    prev_first = get_first_day(add_months(today(), -1))
    prev_last = get_last_day(prev_first)
    done_prev = _ra_done_counts(str(prev_first), str(prev_last))

    ras, missed_list, no_user = [], [], []
    for r in ra_settings:
        info = emp_info.get(r.employee)
        name = (info.employee_name if info else None) or r.employee
        uid = r.user_id or (info.user_id if info else None)
        if not uid:
            no_user.append(name)

        # Target set on the RA record; falls back to the Monthly Target if left blank
        f_month = cint(r.monthly_fertility_target) or (mt["other"] if mt else 0)
        p_month = cint(r.monthly_profile_target) or (mt["profile"] if mt else 0)

        ras.append({
            "id": r.employee,
            "name": name,
            "lab": r.laboratory or "",
            "fertility_target": f_month * months_factor,
            "fertility_done": done_now.get((uid, 0), 0),
            "profile_target": p_month * months_factor,
            "profile_done": done_now.get((uid, 1), 0),
        })

        active_last_month = (
            (not r.effective_from or getdate(r.effective_from) <= prev_last)
            and (not r.effective_to or getdate(r.effective_to) >= prev_first)
        )
        if uid and active_last_month and (f_month or p_month):
            f_prev, p_prev = done_prev.get((uid, 0), 0), done_prev.get((uid, 1), 0)
            if f_prev < f_month or p_prev < p_month:
                missed_list.append({
                    "label": name,
                    "value": f"F {f_prev}/{f_month} · P {p_prev}/{p_month}",
                })

    if no_user:
        notices.append("No User ID found for: " + ", ".join(no_user) + " (their counts show 0).")

    return {
        "period_label": f"FY {fy_label} · {month_name or 'All Months'}",
        "notice": " ".join(notices),
        "lab_completion": {
            "percent": lab_percent,
            "sub": f"{total_done} of {total_target} tests completed",
            "list": lab_list,
        },
        "limit_status": {
            "value": limit_value,
            "sub": "Pending workload vs 3 months' capacity",
            "list": limit_list,
        },
        "missed": {
            "count": len(missed_list),
            "sub": f"Based on {prev_first.strftime('%B %Y')}",
            "list": missed_list,
        },
        "ras": ras,
    }