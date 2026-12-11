import calendar
from html import escape

import frappe
from frappe.utils import cint, formatdate, getdate

from slis_app.api.sample_dates import DONE
from slis_app.slis_app.report.narrative_progress_report import (
    narrative_progress_report as npr,
)

CSS = """
<style>
  .ra-sec { font-family: Arial, Helvetica, sans-serif; color: #000; padding: 0 12px; page-break-before: always; }
  .ra-sec .t { text-align: center; font-size: 12px; font-weight: bold; margin: 4px 0 10px; }
  .ra-sec h4 { font-size: 11px; margin: 12px 0 4px; }
  .ra-sec table { width: 100%; border-collapse: collapse; margin-bottom: 10px; }
  .ra-sec th, .ra-sec td { border: 1px solid #444; padding: 2px 3px; font-size: 8px; text-align: center; background: none; }
  .ra-sec th { font-weight: bold; }
  .ra-sec .l { text-align: left; }
  .ra-sec .note { font-size: 9px; margin: 2px 0; }
</style>
"""


def _e(v):
    return escape(str(v if v is not None else ""))


def _fy_months(month, year):
    fy_year = year if month >= 4 else year - 1
    out = []
    for i in range(12):
        m = 4 + i
        m, y = (m, fy_year) if m <= 12 else (m - 12, fy_year + 1)
        out.append((y, m))
    return out


def _fetch_counts(start, end):
    """{(user, (year, month)): [profile, other]} for completed samples assigned by ToDo."""
    ph = ", ".join(["%s"] * len(DONE))
    rows = frappe.db.sql(
        """
        SELECT DISTINCT t.allocated_to AS usr, ssc.name, ssc.client_type, ssc.number_of_samples,
               ssc.is_master_sample, ssc.enable_profile_sample, ssc.master_profile_sample, ssc.parent_sample,
               IFNULL(par.master_profile_sample, 0) AS parent_profile,
               COALESCE(ssc.completed_date, DATE(ssc.modified)) AS done_date
        FROM `tabToDo` t
        JOIN `tabSoil Sample Collection` ssc ON ssc.name = t.reference_name
        LEFT JOIN `tabSoil Sample Collection` par ON par.name = ssc.parent_sample
        WHERE t.reference_type = 'Soil Sample Collection'
          AND t.status != 'Cancelled'
          AND (IFNULL(ssc.is_master_sample, 0) = 0 OR NOT EXISTS (SELECT 1 FROM `tabSoil Sample Collection` ch WHERE ch.parent_sample = ssc.name))
          AND ssc.status IN ({0})
          AND COALESCE(ssc.completed_date, DATE(ssc.modified)) BETWEEN %s AND %s
        """.format(ph),
        list(DONE) + [start, end],
        as_dict=True,
    )
    child_map = dict(frappe.db.sql(
        """SELECT parent_sample, COUNT(*) FROM `tabSoil Sample Collection`
           WHERE IFNULL(parent_sample, '') != '' GROUP BY parent_sample"""))

    data = {}
    for r in rows:
        count = 1
        if not count:
            continue
        d = getdate(r.done_date)
        is_profile = cint(r.enable_profile_sample) == 1
        cell = data.setdefault((r.usr, (d.year, d.month)), [0, 0])
        cell[0 if is_profile else 1] += count
    return data


def _target(settings, emp, y, m):
    first = getdate("{0}-{1:02d}-01".format(y, m))
    last = getdate("{0}-{1:02d}-{2:02d}".format(y, m, calendar.monthrange(y, m)[1]))
    best = None
    for s in settings:
        if s.employee != emp:
            continue
        if s.effective_from and getdate(s.effective_from) > last:
            continue
        if s.effective_to and getdate(s.effective_to) < first:
            continue
        if best is None or (s.effective_from and (not best.effective_from or s.effective_from > best.effective_from)):
            best = s
    if not best:
        return 0, 0
    return cint(best.monthly_profile_target), cint(best.monthly_fertility_target)


def _group_table(title, emps, months, sel, data, settings, combined=False):
    if not emps:
        return ""
    n = len(emps)
    html = "<h4>{0}</h4><table><tr><th rowspan='2'>Period</th><th colspan='3'>Target (Total of all RAs)</th>".format(_e(title))
    if combined:
        html += "<th colspan='3'>Progress (Total of all RAs)</th></tr><tr>"
        html += "<th>Profile</th><th>Other</th><th>Total</th>" * 2 + "</tr>"
    else:
        html += "".join("<th colspan='3'>{0}</th>".format(_e(e.employee_name)) for e in emps)
        html += "<th rowspan='2'>TOTAL</th><th rowspan='2'>Progress %</th></tr><tr>"
        html += "<th>Profile</th><th>Other</th><th>Total</th>" * (n + 1) + "</tr>"

    tot_tp = tot_to = tot_ap = tot_ao = 0
    per_emp_tot = [[0, 0] for _ in emps]
    for idx, (y, m) in enumerate(months):
        tp = to = 0
        for e in emps:
            p, o = _target(settings, e.name, y, m)
            tp += p
            to += o
        tot_tp += tp
        tot_to += to
        html += "<tr><td class='l'>{0} {1}</td><td>{2}</td><td>{3}</td><td>{4}</td>".format(
            calendar.month_name[m], y, tp, to, tp + to)
        shown = idx <= sel
        ap = ao = 0
        cells = ""
        for i, e in enumerate(emps):
            p, o = data.get((e.user_id, (y, m)), [0, 0])
            ap += p
            ao += o
            per_emp_tot[i][0] += p if shown else 0
            per_emp_tot[i][1] += o if shown else 0
            cells += ("<td>{0}</td><td>{1}</td><td>{2}</td>".format(p, o, p + o) if shown
                      else "<td></td><td></td><td></td>")
        if shown:
            tot_ap += ap
            tot_ao += ao
        if combined:
            html += ("<td>{0}</td><td>{1}</td><td>{2}</td></tr>".format(ap, ao, ap + ao) if shown
                     else "<td></td><td></td><td></td></tr>")
        else:
            pct = "{0:.2f}".format((ap + ao) * 100.0 / (tp + to)) if (shown and (tp + to)) else ""
            html += cells + ("<td>{0}</td><td>{1}</td></tr>".format(ap + ao, pct) if shown
                             else "<td></td><td></td></tr>")

    html += "<tr><th class='l'>Total</th><th>{0}</th><th>{1}</th><th>{2}</th>".format(
        tot_tp, tot_to, tot_tp + tot_to)
    if combined:
        html += "<th>{0}</th><th>{1}</th><th>{2}</th></tr></table>".format(tot_ap, tot_ao, tot_ap + tot_ao)
    else:
        for p, o in per_emp_tot:
            html += "<th>{0}</th><th>{1}</th><th>{2}</th>".format(p, o, p + o)
        tt = tot_tp + tot_to
        html += "<th>{0}</th><th>{1}</th></tr></table>".format(
            tot_ap + tot_ao, "{0:.2f}".format((tot_ap + tot_ao) * 100.0 / tt) if tt else "")
    return html


def ra_pages_html(month, year):
    months = _fy_months(month, year)
    sel = months.index((year, month)) if (year, month) in months else 11
    start = "{0}-{1:02d}-01".format(months[0][0], months[0][1])
    end = "{0}-{1:02d}-{2:02d}".format(year, month, calendar.monthrange(year, month)[1])

    emps = frappe.db.sql(
        """SELECT name, employee_name, user_id, custom_lab_name, custom_et,
                  date_of_joining, relieving_date, custom_date_of_resignation
           FROM `tabEmployee`
           WHERE designation = 'Research Assistant'
             AND IFNULL(user_id, '') != '' AND IFNULL(custom_lab_name, '') != ''
           ORDER BY custom_lab_name, date_of_joining""",
        as_dict=True,
    )
    if not emps:
        return ""

    data = _fetch_counts(start, end)
    settings = frappe.get_all(
        "Research Assistant Target Settings",
        fields=["employee", "monthly_profile_target", "monthly_fertility_target",
                "effective_from", "effective_to"],
    )

    labs = {}
    for e in emps:
        labs.setdefault(e.custom_lab_name, []).append(e)

    period = "{0} {1}".format(calendar.month_name[month], year).upper()
    first = getdate("{0}-{1:02d}-01".format(year, month))
    last = getdate(end)
    out = CSS
    for lab, lab_emps in labs.items():
        contract = [e for e in lab_emps if e.custom_et == "Contract"]
        permanent = [e for e in lab_emps if e.custom_et != "Contract"]
        out += "<div class='ra-sec'><div class='t'>{0}<br>CONSOLIDATED PROGRESS REPORT FOR THE MONTH OF {1}</div>".format(
            _e(lab.upper()), period)
        out += _group_table("Progress - Permanent RAs", permanent, months, sel, data, settings)
        out += _group_table("Progress - Contract RAs", contract, months, sel, data, settings)
        out += _group_table("Combined Progress of Permanent and Contract RAs", lab_emps,
                            months, sel, data, settings, combined=True)
        for e in lab_emps:
            left = e.relieving_date or e.custom_date_of_resignation
            if left and first <= getdate(left) <= last:
                out += "<div class='note'>{0} relieved on {1}</div>".format(_e(e.employee_name), formatdate(left, "dd.MM.yyyy"))
            if e.date_of_joining and first <= getdate(e.date_of_joining) <= last:
                out += "<div class='note'>{0} joined on {1}</div>".format(_e(e.employee_name), formatdate(e.date_of_joining, "dd.MM.yyyy"))
        out += "</div>"
    return out
