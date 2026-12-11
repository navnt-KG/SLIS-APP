"""
slis_app/api/district_office_dashboard.py

District Office dashboard.

How the numbers are built (so every card ties out):
  1. The samples of the logged-in user's district office are loaded ONCE with
     frappe.get_list (permission-aware). Only samples whose `district_office_name`
     equals the user's Employee `custom_district_office_name` are loaded.
  2. Every sample is put into exactly ONE period using its effective date:
         date_of_collection, else collection_date, else creation
  3. Cards, tables, charts and View Data all use those same in-memory rows, so a
     sample can never be counted twice and a card always equals its View Data list.

Counting rule for masters (same as the Compiled Abstract):
  - child and standalone samples count 1 each
  - a master with NO children counts 1
  - a master WITH children counts 0 (its children are counted instead)

Definitions (for the selected financial year):
  Received   = effective date in the FY, status is In Hand or Sent
  In Hand    = Received with an In Hand status
  Sent       = Received with a Sent status
  Pending    = Sent, not completed, not cancelled
  Prev. Year Balance = effective date before the FY, and still open or
                       completed on/after the FY start
  Cumulative = Prev. Year Balance + Received
"""
import frappe
from frappe.utils import getdate

from slis_app.api.sc_dashboard import COMPLETED_STATUSES, build_date_range

DT = "Soil Sample Collection"

# Effective date order: date_of_collection, then collection_date, then creation.
COLLECTION_FIELDS = ("date_of_collection", "collection_date")

UNASSIGNED_LAB = "Not yet assigned to a lab"

IN_HAND_STATUSES_RAW = ["Draft", "Enter File Number", "With Assistant Director"]

SENT_STATUSES_RAW = [
    "Under Lab Verification", "With Senior Chemist", "With Research Assistant",
    "SC Verifying Results", "Transferred", "Returned", "SC Verified Results",
    "AD Verifying Results", "AD Verified Results", "Ready to Publish",
    "Result Published",
]

NOT_PENDING = list(COMPLETED_STATUSES) + ["Cancelled"]


# ======================================================
# STATUS HELPERS
# ======================================================

def _status_options():
    field = frappe.get_meta(DT).get_field("status")
    options = (field.options or "") if field else ""
    return [o.strip() for o in options.split("\n") if o.strip()]


def _match(names, options):
    """Map wanted status names to the real Select options, ignoring case."""
    lookup = {o.lower(): o for o in options}
    return [lookup.get(n.lower(), n) for n in names]


def in_hand_statuses():
    return _match(IN_HAND_STATUSES_RAW, _status_options())


def sent_statuses():
    options = _status_options()
    out = _match(SENT_STATUSES_RAW, options)
    out += [o for o in options if o.startswith("Returned")]
    out += list(COMPLETED_STATUSES)
    return list(dict.fromkeys(out))


def pending_statuses():
    """Sent to a lab, not completed, not cancelled = test in progress."""
    return [s for s in sent_statuses() if s not in NOT_PENDING]


# ======================================================
# OFFICE + MASTER RULE
# ======================================================

def get_user_district_office():
    office = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user, "status": "Active"},
        "custom_district_office_name",
    )
    return (office or "").strip() or None


def _parent_masters():
    """Names of every master that has at least one child (cached per request)."""
    cached = frappe.local.flags.get("_do_parent_masters")
    if cached is None:
        cached = frappe.db.sql_list(
            """SELECT DISTINCT parent_sample FROM `tabSoil Sample Collection`
               WHERE IFNULL(parent_sample, '') != ''"""
        )
        frappe.local.flags["_do_parent_masters"] = cached
    return cached


def _load_samples(office):
    """Every counted sample of this office (masters with children excluded)."""
    if not office:
        frappe.throw("No district office mapped to your Employee profile.")

    filters = {"district_office_name": office}
    parents = _parent_masters()
    if parents:
        filters["name"] = ["not in", parents]

    return frappe.get_list(
        DT,
        filters=filters,
        fields=["name", "status", "target_lab", "name_of_type",
                *COLLECTION_FIELDS, "creation", "modified"],
        order_by="modified desc",
        limit_page_length=0,
    )


# ======================================================
# CLASSIFICATION (each sample lands in exactly one bucket)
# ======================================================

def _effective_date(r):
    for value in (r.get("date_of_collection"), r.get("collection_date"), r.get("creation")):
        if value:
            return getdate(value)
    return None


def _classify(rows, year):
    """Return a dict of row lists for the selected financial year."""
    start, end = build_date_range(year, None)
    start, end = getdate(start), getdate(end)

    hand_set = set(in_hand_statuses())
    sent_set = set(sent_statuses())
    pending_set = set(pending_statuses())
    completed_set = set(COMPLETED_STATUSES)
    not_pending = set(NOT_PENDING)

    prev, received = [], []
    for r in rows:
        d = _effective_date(r)
        if not d:
            continue
        st = r.status

        if start <= d <= end:
            if st in hand_set or st in sent_set:
                received.append(r)
        elif d < start:
            if st not in not_pending:
                prev.append(r)                       # still open
            elif st in completed_set and getdate(r.modified) >= start:
                prev.append(r)                       # completed during this FY

    return {
        "prev": prev,
        "received": received,
        "in_hand": [r for r in received if r.status in hand_set],
        "sent": [r for r in received if r.status in sent_set],
        "completed": [r for r in received if r.status in completed_set],
        "results": [r for r in received if r.status == "Result Published"],
        "pending": [r for r in received if r.status in pending_set],
        "cumulative": prev + received,
    }


# ======================================================
# LABORATORY-WISE TABLE
# ======================================================

def _lab_wise_table(buckets):
    """One row per target lab: in hand + sent (with its breakdown)."""
    pending_set = set(pending_statuses())
    labs = {}

    def row(name):
        return labs.setdefault(name, {
            "laboratory": name,
            "in_hand": 0,
            "sent": 0,
            "pending": 0,
            "completed": 0,
            "published": 0,
            "transferred": 0,
        })

    for r in buckets["sent"]:
        lab = (r.target_lab or "").strip()
        if not lab:
            continue
        l = row(lab)
        l["sent"] += 1
        if r.status in COMPLETED_STATUSES:
            l["completed"] += 1
        if r.status == "Result Published":
            l["published"] += 1
        if r.status in pending_set:
            l["pending"] += 1
        if r.status == "Transferred":
            l["transferred"] += 1

    for r in buckets["in_hand"]:
        row((r.target_lab or "").strip() or UNASSIGNED_LAB)["in_hand"] += 1

    return sorted(
        labs.values(),
        key=lambda x: (x["laboratory"] == UNASSIGNED_LAB, -x["sent"], x["laboratory"]),
    )


# ======================================================
# SCHEME-WISE TABLE
# ======================================================

def _scheme_wise_table(buckets):
    """One row per (target lab, scheme) for samples sent in the financial year."""
    pending_set = set(pending_statuses())
    combos = {}

    for r in buckets["sent"]:
        lab = (r.target_lab or "").strip()
        if not lab:
            continue
        scheme = (r.name_of_type or "").strip() or "Not specified"
        c = combos.setdefault((lab, scheme), {
            "laboratory": lab,
            "scheme": scheme,
            "samples": 0,
            "pending": 0,
            "completed": 0,
            "published": 0,
        })
        c["samples"] += 1
        if r.status in COMPLETED_STATUSES:
            c["completed"] += 1
        if r.status == "Result Published":
            c["published"] += 1
        if r.status in pending_set:
            c["pending"] += 1

    return sorted(combos.values(), key=lambda x: (x["laboratory"], -x["samples"], x["scheme"]))


# ======================================================
# CARDS + TABLES
# ======================================================

@frappe.whitelist()
def get_district_dashboard_data(selected_year=None):
    if not selected_year:
        return {"error": "no_year"}

    office = get_user_district_office()
    if not office:
        return {"error": "no_office"}

    meta = frappe.get_meta(DT)
    for fieldname in ("district_office_name", "target_lab", "name_of_type",
                      "parent_sample", *COLLECTION_FIELDS):
        if not meta.has_field(fieldname):
            frappe.throw(f"Field '{fieldname}' not found in {DT}.")

    start, end = build_date_range(selected_year, None)
    buckets = _classify(_load_samples(office), selected_year)

    return {
        "office": office,
        "period": {"start": start, "end": end},
        "cards": {
            "prev_year_balance": len(buckets["prev"]),
            "samples_received_year": len(buckets["received"]),
            "in_hand": len(buckets["in_hand"]),
            "samples_sent": len(buckets["sent"]),
            "cumulative_total": len(buckets["cumulative"]),
            "analysis_completed": len(buckets["completed"]),
            "results_received": len(buckets["results"]),
            "pending_samples": len(buckets["pending"]),
        },
        "lab_table": _lab_wise_table(buckets),
        "scheme_table": _scheme_wise_table(buckets),
    }


# ======================================================
# VIEW DATA
# ======================================================

CARD_TO_BUCKET = {
    "prev_balance": "prev",
    "received": "received",
    "in_hand": "in_hand",
    "sent": "sent",
    "cumulative": "cumulative",
    "completed": "completed",
    "results": "results",
    "pending": "pending",
}


@frappe.whitelist()
def get_district_view_data(card=None, selected_year=None):
    """Returns {"mode": "names", "names": [...]} taken from the very same rows
    the card counted, so the list always matches the card."""
    if not selected_year:
        return {"error": "no_year"}

    office = get_user_district_office()
    if not office:
        return {"error": "no_office"}

    key = CARD_TO_BUCKET.get(card)
    if not key:
        frappe.throw("Unknown card.")

    buckets = _classify(_load_samples(office), selected_year)
    names = [r.name for r in buckets[key]]
    return {"mode": "names", "count": len(names), "names": names}