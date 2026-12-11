import calendar
from datetime import date

import frappe
from frappe import _
from frappe.utils import cint

MONTHS = [calendar.month_name[i] for i in range(1, 13)]

# order of the groups in the paragraph (lower case); anything else follows alphabetically
GROUP_ORDER = ["special", "mam", "nmsa", "nsmp fertility", "nsmp profile", "nsmp", "farmer", "farmers"]
# wording used in the sentence (default: the value as stored)
GROUP_TEXT = {"farmer": "farmers", "farmers": "farmers", "special": "special"}
# groups whose samples come straight to the lab, so they print "received at <lab code>"
DIRECT_GROUPS = ["farmer", "farmers"]


def _month_number(month):
    month = str(month).strip()
    if month.isdigit():
        return int(month)
    if month.title() in MONTHS:
        return MONTHS.index(month.title()) + 1
    frappe.throw(_("Invalid month: {0}").format(month))


def _make_source_resolver():
    """Returns a function that turns custom_collection_department into a readable office name."""
    df = frappe.get_meta("Soil Sample Collection").get_field("custom_collection_department")
    target = df.options if df and df.fieldtype == "Link" else None
    title_field = frappe.get_meta(target).title_field if target else None
    cache = {}

    def resolve(value):
        if not value:
            return ""
        if value not in cache:
            name = None
            if target and title_field:
                name = frappe.db.get_value(target, value, title_field)
            cache[value] = name or value
        return cache[value]

    return resolve


def _breakdown_text(groups, lab_code):
    parts = []
    for g in groups:
        text = "{0} {1} samples".format(g["samples"], g["label"])
        if g["source"]:
            text += " received from {0}".format(g["source"])
        elif g["key"] in DIRECT_GROUPS and lab_code:
            text += " received at {0}".format(lab_code)
        parts.append(text)

    if len(parts) > 1:
        return ", ".join(parts[:-1]) + " and " + parts[-1]
    return "".join(parts)


@frappe.whitelist()
def get_npr_figures(lab, month, year):
    frappe.has_permission("NPR", "read", throw=True)

    month = _month_number(month)
    year = cint(year)
    start = date(year, month, 1)
    end = date(year, month, calendar.monthrange(year, month)[1])

    lab_code = ""
    if frappe.get_meta("Soil Laboratory").has_field("lab_code"):
        lab_code = frappe.db.get_value("Soil Laboratory", lab, "lab_code") or ""

    result = {
        "total_samples": 0,
        "total_estimations": 0,
        "rows": [],
        "breakdown": [],
        "breakdown_text": "",
        "lab_code": lab_code,
    }

    # RAs of this lab (same flag the RA Wise Report uses)
    employees = frappe.get_all(
        "Employee",
        filters={"custom_soil_sample_tester": 1, "custom_lab_name": lab},
        fields=["name", "employee_name", "user_id"],
    )
    emp_by_user = {e.user_id: e for e in employees if e.user_id}
    if not emp_by_user:
        return result

    records = frappe.get_all(
        "Soil Sample Collection",
        filters={"status": "completed", "completed_date": ["between", [start, end]]},
        fields=[
            "name", "client_type", "type_of_collection", "name_of_type",
            "total_parameter_count", "number_of_samples", "custom_collection_department",
        ],
    )
    if not records:
        return result

    # who each sample is assigned to (first ToDo wins, as in the report)
    todo_user = {}
    for t in frappe.get_all(
        "ToDo",
        filters={
            "reference_type": "Soil Sample Collection",
            "reference_name": ["in", [r.name for r in records]],
        },
        fields=["reference_name", "allocated_to"],
        order_by="creation asc",
    ):
        todo_user.setdefault(t.reference_name, t.allocated_to)

    scheme_cache = {}

    def uses_total(r):
        if r.client_type == "Department" and r.type_of_collection == "Scheme" and r.name_of_type:
            if r.name_of_type not in scheme_cache:
                scheme_cache[r.name_of_type] = cint(
                    frappe.db.get_value(
                        "Scheme or Programs", r.name_of_type, "count_the_total_parameter"
                    )
                )
            return scheme_cache[r.name_of_type]
        return 1

    # keep only samples assigned to an RA of this lab
    mine = []
    for r in records:
        emp = emp_by_user.get(todo_user.get(r.name))
        if emp:
            mine.append((r, emp, uses_total(r)))
    if not mine:
        return result

    # test-wise schemes: add up parameter counts from Test Details
    testwise_names = [r.name for r, emp, total_mode in mine if not total_mode]
    test_sum = {}
    if testwise_names:
        for t in frappe.get_all(
            "Test Details",
            filters={"parent": ["in", testwise_names], "parenttype": "Soil Sample Collection"},
            fields=["parent", "test_name", "parameter_count"],
        ):
            if t.test_name:
                test_sum[t.parent] = test_sum.get(t.parent, 0) + cint(t.parameter_count)

    resolve_source = _make_source_resolver()

    figures = {}
    groups = {}
    for r, emp, total_mode in mine:
        samples = cint(r.number_of_samples or 1)

        # per-RA figures
        row = figures.setdefault(
            emp.name,
            {"employee": emp.name, "employee_name": emp.employee_name, "samples": 0, "estimations": 0},
        )
        row["samples"] += samples
        row["estimations"] += (
            cint(r.total_parameter_count) if total_mode else test_sum.get(r.name, 0)
        )

        # paragraph grouping: scheme (or client type) + sending ADSS office
        if r.client_type == "Department":
            label = r.name_of_type or r.type_of_collection or "Department"
            source = resolve_source(r.custom_collection_department)
        else:
            label = r.client_type or "Other"
            source = ""
        key = (label.strip().lower(), source)
        if key not in groups:
            groups[key] = {
                "key": key[0],
                "label": GROUP_TEXT.get(key[0], label),
                "source": source,
                "samples": 0,
            }
        groups[key]["samples"] += samples

    def sort_key(g):
        pos = GROUP_ORDER.index(g["key"]) if g["key"] in GROUP_ORDER else len(GROUP_ORDER)
        return (pos, g["key"], g["source"])

    breakdown = sorted(groups.values(), key=sort_key)
    rows = sorted(figures.values(), key=lambda x: x["employee_name"] or "")

    result.update(
        {
            "total_samples": sum(x["samples"] for x in rows),
            "total_estimations": sum(x["estimations"] for x in rows),
            "rows": rows,
            "breakdown": breakdown,
            "breakdown_text": _breakdown_text(breakdown, lab_code),
        }
    )
    return result