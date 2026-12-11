# import calendar
# from datetime import date
# from html import escape

# import frappe
# from frappe import _

# # CHANGE THIS to the real path of the Narrative Progress Report script
# from slis_app.slis_app.report.narrative_progress_report import (
#     narrative_progress_report as npr_report,
# )

# MONTHS = [calendar.month_name[i] for i in range(1, 13)]


# def _month_number(month):
#     month = str(month).strip()
#     if month.isdigit():
#         return int(month)
#     if month.title() in MONTHS:
#         return MONTHS.index(month.title()) + 1
#     frappe.throw(_("Invalid month: {0}").format(month))


# def _esc(value):
#     return escape(str(value if value is not None else ""))


# CSS = """
# <style>
#   .abs-tables { font-family: Arial, Helvetica, sans-serif; color: #000; padding: 0 20px; }
#   .abs-tables h4 { font-size: 12px; margin: 16px 0 2px; }
#   .abs-tables .sub { font-size: 10px; margin-bottom: 6px; }
#   .abs-tables table { width: 100%; border-collapse: collapse; margin-bottom: 16px; page-break-inside: avoid; }
#   .abs-tables th, .abs-tables td { border: 1px solid #444; padding: 3px 4px; font-size: 9px; text-align: center; word-break: break-word; }
#   .abs-tables th { background: #eee; }
#   .abs-tables .left { text-align: left; }
# </style>
# """


# def _progress_table(rows):
#     keys = ["profile_target", "other_target", "target", "dm", "pt", "pending"]
#     totals = dict.fromkeys(keys, 0)
#     html = ("<table><tr><th>Name</th><th>Profile Target</th><th>Other Target</th>"
#             "<th>Total Target</th><th>DM</th><th>PT</th><th>Pending</th></tr>")
#     for r in rows:
#         html += "<tr><td class='left'>{0}</td>".format(_esc(r.get("name")))
#         for k in keys:
#             v = int(r.get(k) or 0)
#             totals[k] += v
#             html += "<td>{0}</td>".format(v)
#         html += "</tr>"
#     html += "<tr><th class='left'>Total</th>"
#     html += "".join("<th>{0}</th>".format(totals[k]) for k in keys)
#     html += "</tr></table>"
#     return html


# def _pending_table(data):
#     clients = sorted(data.get("clients", []))
#     html = "<table><tr><th>Lab</th>"
#     html += "".join("<th>{0}</th>".format(_esc(c)) for c in clients)
#     html += "<th>Total Pending</th></tr>"

#     totals = dict.fromkeys(clients, 0)
#     grand = 0
#     for r in data.get("rows", []):
#         html += "<tr><td class='left'>{0}</td>".format(_esc(r.get("lab_name")))
#         for c in clients:
#             v = int(r.get(c) or 0)
#             totals[c] += v
#             html += "<td>{0}</td>".format(v)
#         t = int(r.get("total_pending") or 0)
#         grand += t
#         html += "<td>{0}</td></tr>".format(t)

#     html += "<tr><th class='left'>Total</th>"
#     html += "".join("<th>{0}</th>".format(totals[c]) for c in clients)
#     html += "<th>{0}</th></tr></table>".format(grand)
#     return html


# def _details_table(data):
#     if not data.get("show") or not data.get("labs"):
#         return ""
#     labs = data["labs"]
#     html = "<table><tr><th rowspan='2'>Particular</th>"
#     html += "".join("<th colspan='2'>{0}</th>".format(_esc(l)) for l in labs)
#     html += "</tr><tr>" + "<th>DM</th><th>PT</th>" * len(labs) + "</tr>"

#     for row in data.get("rows", []):
#         html += "<tr><td class='left'>{0}</td>".format(_esc(row.get("particular")))
#         for l in labs:
#             v = row.get("labs", {}).get(l, {})
#             html += "<td>{0}</td><td>{1}</td>".format(v.get("dm", 0), v.get("pt", 0))
#         html += "</tr>"

#     html += "<tr><th class='left'>Grand Total</th>"
#     for l in labs:
#         v = data.get("grand_total", {}).get(l, {})
#         html += "<th>{0}</th><th>{1}</th>".format(v.get("dm", 0), v.get("pt", 0))
#     html += "</tr></table>"
#     return html


# @frappe.whitelist()
# def get_abstract_tables_html(month, year):
#     frappe.has_permission("Compiled Abstract", "read", throw=True)

#     month = _month_number(month)
#     year = int(year)
#     month_name = calendar.month_name[month]

#     if date(year, month, 1) > date.today():
#         return "<p>No data for {0} {1} (future month).</p>".format(month_name, year)

#     fy_name, fy_start, _fy_end = npr_report.get_financial_year_range(month, year)
#     month_end = npr_report.get_month_end_date(month, year)

#     # Run the existing report functions as Administrator so they return ALL labs
#     # (no RA / Soil Intaker L2 filtering), then restore the real user.
#     original_user = frappe.session.user
#     frappe.set_user("Administrator")
#     try:
#         progress = npr_report.get_data({}, month, year, fy_name, fy_start)
#         pending = npr_report.get_session_two_data(ra=False, user="Administrator")
#         details = npr_report.get_details_of_samples_data(
#             user="Administrator", ra=False, month=month, year=year,
#             fy_start=fy_start, month_end=month_end,
#         )
#     finally:
#         frappe.set_user(original_user)

#     sub = "Month of {0} {1} (Financial Year {2})".format(month_name, year, fy_name)
#     return (
#         CSS
#         + "<div class='abs-tables'>"
#         # + "<h4>Narrative Progress Report</h4><div class='sub'>{0}</div>".format(sub)
#         + _progress_table(progress)
#         + "<h4>Pending Work</h4>"
#         + _pending_table(pending)
#         + "<h4>Details of Samples</h4>"
#         + _details_table(details)
#         + "</div>"
#     )



import calendar
from datetime import date
from html import escape

import frappe
from frappe import _
from slis_app.api import abstract_sections as sec
from slis_app.api.abstract_ra import ra_pages_html

# CHANGE THIS to the real path of the Narrative Progress Report script
from slis_app.slis_app.report.narrative_progress_report import (
    narrative_progress_report as npr_report,
)

MONTHS = [calendar.month_name[i] for i in range(1, 13)]


def _month_number(month):
    month = str(month).strip()
    if month.isdigit():
        return int(month)
    if month.title() in MONTHS:
        return MONTHS.index(month.title()) + 1
    frappe.throw(_("Invalid month: {0}").format(month))


def _esc(value):
    return escape(str(value if value is not None else ""))


CSS = """
<style>
  .abs-tables { font-family: Arial, Helvetica, sans-serif; color: #000; padding: 0 20px; }
  .abs-tables .main-title { text-align: center; font-size: 13px; font-weight: bold; margin: 4px 0 14px; }
  .abs-tables h4 { font-size: 12px; margin: 16px 0 6px; }
  .abs-tables table { width: 100%; border-collapse: collapse; margin-bottom: 16px; page-break-inside: avoid; }
  .abs-tables th, .abs-tables td { border: 1px solid #444; padding: 3px 4px; font-size: 9px; text-align: center; word-break: break-word; background: none; }
  .abs-tables th { font-weight: bold; }
  .abs-tables .left { text-align: left; }
</style>
"""


def _progress_table(rows):
    keys = ["profile_target", "other_target", "target", "dm", "pt", "pending"]
    totals = dict.fromkeys(keys, 0)
    html = ("<table><tr><th>Name</th><th>Profile Target</th><th>Other Target</th>"
            "<th>Total Target</th><th>DM</th><th>PT</th><th>Pending</th></tr>")
    for r in rows:
        html += "<tr><td class='left'>{0}</td>".format(_esc(r.get("name")))
        for k in keys:
            v = int(r.get(k) or 0)
            totals[k] += v
            html += "<td>{0}</td>".format(v)
        html += "</tr>"
    html += "<tr><th class='left'>Total</th>"
    html += "".join("<th>{0}</th>".format(totals[k]) for k in keys)
    html += "</tr></table>"
    return html


def _pending_table(data):
    clients = sorted(data.get("clients", []))
    html = "<table><tr><th>Lab</th>"
    html += "".join("<th>{0}</th>".format(_esc(c)) for c in clients)
    html += "<th>Total Pending</th></tr>"

    totals = dict.fromkeys(clients, 0)
    grand = 0
    for r in data.get("rows", []):
        html += "<tr><td class='left'>{0}</td>".format(_esc(r.get("lab_name")))
        for c in clients:
            v = int(r.get(c) or 0)
            totals[c] += v
            html += "<td>{0}</td>".format(v)
        t = int(r.get("total_pending") or 0)
        grand += t
        html += "<td>{0}</td></tr>".format(t)

    html += "<tr><th class='left'>Total</th>"
    html += "".join("<th>{0}</th>".format(totals[c]) for c in clients)
    html += "<th>{0}</th></tr></table>".format(grand)
    return html


def _details_table(data):
    if not data.get("show") or not data.get("labs"):
        return ""
    labs = data["labs"]
    html = "<table><tr><th rowspan='2'>Particular</th>"
    html += "".join("<th colspan='2'>{0}</th>".format(_esc(l)) for l in labs)
    html += "</tr><tr>" + "<th>DM</th><th>PT</th>" * len(labs) + "</tr>"

    for row in data.get("rows", []):
        html += "<tr><td class='left'>{0}</td>".format(_esc(row.get("particular")))
        for l in labs:
            v = row.get("labs", {}).get(l, {})
            html += "<td>{0}</td><td>{1}</td>".format(v.get("dm", 0), v.get("pt", 0))
        html += "</tr>"

    html += "<tr><th class='left'>Grand Total</th>"
    for l in labs:
        v = data.get("grand_total", {}).get(l, {})
        html += "<th>{0}</th><th>{1}</th>".format(v.get("dm", 0), v.get("pt", 0))
    html += "</tr></table>"
    return html


def _revenue_table(month, year):
    """Non tax revenue per lab (Farmer + Consultancy samples only).
    DM = payments in the month, PT = payments from FY start to month end."""
    last_day = calendar.monthrange(year, month)[1]
    month_start = "{0}-{1:02d}-01".format(year, month)
    month_end = "{0}-{1:02d}-{2:02d}".format(year, month, last_day)
    fy_start = "{0}-04-01".format(year if month >= 4 else year - 1)

    rows = frappe.db.sql(
        """
        SELECT COALESCE(NULLIF(ssc.lab_name, ''), ssc.target_lab, 'Unassigned') AS lab,
               SUM(CASE WHEN tsp.payment_date BETWEEN %(ms)s AND %(me)s
                        THEN IFNULL(tsp.net_payable_amount, 0) ELSE 0 END) AS dm,
               SUM(IFNULL(tsp.net_payable_amount, 0)) AS pt
        FROM `tabSoil Sample Payment` tsp
        JOIN `tabSoil Sample Collection` ssc ON ssc.name = tsp.soil_sample_id
        WHERE ssc.client_type IN ('Farmer', 'Consultancy')
          AND tsp.payment_date BETWEEN %(fs)s AND %(me)s
          AND IFNULL(tsp.docstatus, 0) != 2
        GROUP BY lab
        """,
        {"ms": month_start, "me": month_end, "fs": fy_start},
        as_dict=True,
    )
    by_lab = {r.lab: r for r in rows}

    # every lab appears, even with zero collection
    lab_names = frappe.get_all("Soil Laboratory", pluck="name", order_by="name")
    for extra in by_lab:
        if extra not in lab_names:
            lab_names.append(extra)

    html = ("<table><tr><th rowspan='2'>Sl. No</th><th rowspan='2'>Laboratory</th>"
            "<th colspan='2'>Non tax revenue collected</th></tr>"
            "<tr><th>DM (Rs)</th><th>PT (Rs)</th></tr>")
    t_dm = t_pt = 0
    for i, lab in enumerate(lab_names, 1):
        r = by_lab.get(lab)
        dm = float(r.dm or 0) if r else 0
        pt = float(r.pt or 0) if r else 0
        t_dm += dm
        t_pt += pt
        html += "<tr><td>{0}</td><td class='left'>{1}</td><td>{2:,.0f}</td><td>{3:,.0f}</td></tr>".format(
            i, _esc(lab), dm, pt)
    html += "<tr><th></th><th class='left'>TOTAL</th><th>{0:,.0f}</th><th>{1:,.0f}</th></tr></table>".format(
        t_dm, t_pt)
    return html   

@frappe.whitelist()
def get_abstract_tables_html(month, year):
    frappe.has_permission("Compiled Abstract", "read", throw=True)

    month = _month_number(month)
    year = int(year)
    month_name = calendar.month_name[month]

    if date(year, month, 1) > date.today():
        return "<p>No data for {0} {1} (future month).</p>".format(month_name, year)

    fy_name, fy_start, _fy_end = npr_report.get_financial_year_range(month, year)
    month_end = npr_report.get_month_end_date(month, year)

    # Run the existing report functions as Administrator so they return ALL labs
    # (no RA / Soil Intaker L2 filtering), then restore the real user.
    original_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        progress = npr_report.get_data({}, month, year, fy_name, fy_start)
        pending = npr_report.get_session_two_data(ra=False, user="Administrator")
        details = npr_report.get_details_of_samples_data(
            user="Administrator", ra=False, month=month, year=year,
            fy_start=fy_start, month_end=month_end,
        )
    finally:
        frappe.set_user(original_user)

        period = "{0} {1}".format(month_name, year)
    first = "<div class='abs-tables'>"
    nxt = "<div class='abs-tables' style='page-break-before: always; break-before: page;'>"
    return (
        CSS
        + first
        + "<div class='main-title'>CONSOLIDATED PROGRESS REPORT FOR THE MONTH OF {0}</div>".format(period.upper())
        + "<h4>Samples analysed in the month of {0}</h4>".format(period)
        + sec.section1(month, year)
        + "</div>"
        + nxt
        + "<h4>Details of Non Tax revenue collection for the month of {0}</h4>".format(period)
        + _revenue_table(month, year)
        + "</div>"
        + nxt
        + "<h4>Pending Sample status for the month of {0}</h4>".format(period)
        + sec.section3()
        + "</div>"
        + nxt
        + "<h4>Details of Samples for the month of {0}</h4>".format(period)
        + sec.section4(month, year)
        + "</div>"
        + ra_pages_html(month, year)
    )
