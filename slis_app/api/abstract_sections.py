import calendar
from html import escape

import frappe
from frappe.utils import cint

from slis_app.api.sample_dates import DONE

# Which sample rows are counted (each counts as 1). Change this one line to switch the rule.
COUNT_COND = "(IFNULL(ssc.is_master_sample, 0) = 0 OR NOT EXISTS (SELECT 1 FROM `tabSoil Sample Collection` ch WHERE ch.parent_sample = ssc.name))"

PENDING = ("With Senior Chemist", "Under Lab Verification", "With Research Assistant")

LAB_EXPR = "CASE WHEN ssc.client_type = 'Department' THEN ssc.target_lab ELSE ssc.lab_name END"
CAT_EXPR = """CASE
    WHEN IFNULL(ssc.custom_campaign_name, '') != '' THEN
        CONCAT('Campaign', CASE WHEN IFNULL(ssc.name_of_type, '') != ''
                           THEN CONCAT(' - ', ssc.name_of_type) ELSE '' END)
    WHEN ssc.client_type IN ('Farmer', 'Consultancy') THEN ssc.client_type
    ELSE CONCAT('Scheme - ', IFNULL(NULLIF(ssc.name_of_type, ''), 'Other'))
END"""


def _e(v):
    return escape(str(v if v is not None else ""))


def _range(month, year):
    last = calendar.monthrange(year, month)[1]
    return {
        "ms": "{0}-{1:02d}-01".format(year, month),
        "me": "{0}-{1:02d}-{2:02d}".format(year, month, last),
        "fs": "{0}-04-01".format(year if month >= 4 else year - 1),
        "st": tuple(DONE),
    }


def _labs():
    return frappe.get_all("Soil Laboratory", pluck="name", order_by="name")


def _targets():
    mt = frappe.get_all("Monthly Target",
                        fields=["name", "profile_sample_count", "other_sample_count"],
                        order_by="creation desc", limit=1)
    if not mt:
        return {}
    mt = mt[0]
    rows = frappe.get_all(
        "Lab Target",
        filters={"parent": mt.name, "parenttype": "Monthly Target", "parentfield": "lab_target"},
        fields=["lab_name", "ra_count", "monthly_target"], order_by="idx asc")
    out = {}
    for r in rows:
        if r.lab_name in out:
            continue
        ra = cint(r.ra_count)
        out[r.lab_name] = (ra * cint(mt.profile_sample_count),
                           ra * cint(mt.other_sample_count),
                           cint(r.monthly_target))
    return out


def _done(month, year):
    """[(lab, category, dm, pt)] for completed samples."""
    return frappe.db.sql(
        """
        SELECT {lab} AS lab, {cat} AS cat,
               SUM(CASE WHEN COALESCE(ssc.completed_date, DATE(ssc.modified))
                        BETWEEN %(ms)s AND %(me)s THEN 1 ELSE 0 END) AS dm,
               COUNT(*) AS pt
        FROM `tabSoil Sample Collection` ssc
        WHERE {cond} AND ssc.status IN %(st)s
          AND COALESCE(ssc.completed_date, DATE(ssc.modified)) BETWEEN %(fs)s AND %(me)s
        GROUP BY lab, cat
        """.format(lab=LAB_EXPR, cat=CAT_EXPR, cond=COUNT_COND),
        _range(month, year), as_dict=True)


def section1(month, year):
    targets = _targets()
    dm, pt = {}, {}
    for r in _done(month, year):
        dm[r.lab] = dm.get(r.lab, 0) + cint(r.dm)
        pt[r.lab] = pt.get(r.lab, 0) + cint(r.pt)
    labs = _labs()
    html = ("<table><tr><th>Name</th><th>Profile Target</th><th>Other Target</th>"
            "<th>Total Target</th><th>DM</th><th>PT</th><th>Pending</th></tr>")
    tot = [0] * 6
    for lab in labs:
        p, o, t = targets.get(lab, (0, 0, 0))
        d, c = dm.get(lab, 0), pt.get(lab, 0)
        pend = max(t - d, 0)
        vals = [p, o, t, d, c, pend]
        tot = [a + b for a, b in zip(tot, vals)]
        html += "<tr><td class='left'>{0}</td>{1}</tr>".format(
            _e(lab), "".join("<td>{0}</td>".format(v) for v in vals))
    html += "<tr><th class='left'>Total</th>{0}</tr></table>".format(
        "".join("<th>{0}</th>".format(v) for v in tot))
    return html


def section3():
    rows = frappe.db.sql(
        """
        SELECT {lab} AS lab, {cat} AS cat, COUNT(*) AS n
        FROM `tabSoil Sample Collection` ssc
        WHERE {cond} AND (ssc.status IN %(st)s OR ssc.status LIKE 'Returned%%')
        GROUP BY lab, cat
        """.format(lab=LAB_EXPR, cat=CAT_EXPR, cond=COUNT_COND),
        {"st": PENDING}, as_dict=True)
    cats = sorted({r.cat for r in rows})
    grid = {(r.lab, r.cat): cint(r.n) for r in rows}
    html = "<table><tr><th>Lab</th>{0}<th>Total Pending</th></tr>".format(
        "".join("<th>{0}</th>".format(_e(c)) for c in cats))
    col = dict.fromkeys(cats, 0)
    grand = 0
    for lab in _labs():
        html += "<tr><td class='left'>{0}</td>".format(_e(lab))
        t = 0
        for c in cats:
            v = grid.get((lab, c), 0)
            col[c] += v
            t += v
            html += "<td>{0}</td>".format(v)
        grand += t
        html += "<td>{0}</td></tr>".format(t)
    html += "<tr><th class='left'>Total</th>{0}<th>{1}</th></tr></table>".format(
        "".join("<th>{0}</th>".format(col[c]) for c in cats), grand)
    return html


def section4(month, year):
    rows = _done(month, year)
    labs = _labs()
    cats = sorted({r.cat for r in rows})
    grid = {(r.lab, r.cat): (cint(r.dm), cint(r.pt)) for r in rows}
    html = "<table><tr><th rowspan='2'>Particular</th>{0}</tr><tr>{1}</tr>".format(
        "".join("<th colspan='2'>{0}</th>".format(_e(l)) for l in labs),
        "<th>DM</th><th>PT</th>" * len(labs))
    gt = {l: [0, 0] for l in labs}
    for c in cats:
        html += "<tr><td class='left'>{0}</td>".format(_e(c))
        for l in labs:
            d, p = grid.get((l, c), (0, 0))
            gt[l][0] += d
            gt[l][1] += p
            html += "<td>{0}</td><td>{1}</td>".format(d, p)
        html += "</tr>"
    html += "<tr><th class='left'>Grand Total</th>{0}</tr></table>".format(
        "".join("<th>{0}</th><th>{1}</th>".format(*gt[l]) for l in labs))
    return html
