import frappe
from frappe import _
from frappe.utils import getdate, strip_html

DOCTYPE = "Soil Sample Collection"

# workflow status  ->  report column
STATUS_TO_COLUMN = {
    "SC Verifying Results": "test_completed",
    "SC Verified Results": "test_completed",
    "AD Verifying Results": "test_completed",
    "AD Verified Results": "test_completed",
    "Ready to Publish": "result_published",
    "Result Published": "result_published",
    "Transferred": "sample_transferred",
    "Returned": "sample_returned",
    "Rejected": "sample_rejected",
}

# columns where the FIRST occurrence is used; all others use the LAST occurrence
# (a sample can be rejected / transferred more than once)
USE_FIRST = {"test_completed", "result_published"}

COLUMNS = [
    "test_completed",
    "result_published",
    "sample_transferred",
    "sample_returned",
    "sample_rejected",
]


def execute(filters=None):
    filters = frappe._dict(filters or {})
    return get_columns(), get_data(filters)


def get_columns():
    def date_col(label, fieldname, width=150):
        return {"label": _(label), "fieldname": fieldname, "fieldtype": "Date", "width": width}

    return [
        {
            "label": _("Collection ID"),
            "fieldname": "collection_id",
            "fieldtype": "Link",
            "options": DOCTYPE,
            "width": 190,
        },
        {
            "label": _("Current Status"),
            "fieldname": "current_status",
            "fieldtype": "Data",
            "width": 170,
        },
        date_col("Received in Lab", "received_in_lab"),
        date_col("Assigned for Test", "assigned_for_test"),
        date_col("Test Completed", "test_completed"),
        date_col("Result Published", "result_published"),
        date_col("Sample Transferred", "sample_transferred"),
        date_col("Sample Returned", "sample_returned"),
        date_col("Sample Rejected", "sample_rejected"),
    ]


def get_data(filters):
    # ---- 1. collections ----
    coll_filters = {}

    if filters.get("collection_id"):
        coll_filters["name"] = filters.collection_id
    if filters.get("from_date") and filters.get("to_date"):
        coll_filters["creation"] = ["between", [filters.from_date, filters.to_date + " 23:59:59"]]
    elif filters.get("from_date"):
        coll_filters["creation"] = [">=", filters.from_date]
    elif filters.get("to_date"):
        coll_filters["creation"] = ["<=", filters.to_date + " 23:59:59"]

    collections = frappe.get_all(
        DOCTYPE,
        filters=coll_filters,
        fields=[
            "name",
            "status",
            "modified",
            "parent_sample",
            "assigned_to_lab_date",
            "assigned_to_ra__date",
            "is_master_sample",
            "master_profile_sample",
        ],
        order_by="creation desc",
    )

    # skip samples where EITHER master field is set
    collections = [
        c for c in collections
        if not (c.is_master_sample or c.master_profile_sample)
    ]

    if not collections:
        return []

    names = [c.name for c in collections]

    # parents are needed ONLY to borrow their workflow history
    # (they may be hidden from the report itself by the master filter)
    parent_names = list({c.parent_sample for c in collections if c.parent_sample})
    lookup_names = list(set(names) | set(parent_names))

    parent_info = {}
    if parent_names:
        for p in frappe.get_all(
            DOCTYPE,
            filters={"name": ["in", parent_names]},
            fields=["name", "status", "modified"],
        ):
            parent_info[p.name] = p

    history = {}      # docname -> {column: date}
    ra_fallback = {}  # docname -> first date it went to "With Research Assistant"

    def record(docname, new_status, when):
        """Store one status change into history."""
        if not new_status:
            return

        if new_status == "With Research Assistant":
            ra_fallback.setdefault(docname, when)

        col = STATUS_TO_COLUMN.get(new_status)
        if not col:
            return

        doc_hist = history.setdefault(docname, {})

        if col in USE_FIRST:
            doc_hist.setdefault(col, when)   # keep earliest
        else:
            doc_hist[col] = when             # keep latest

    # ---- 2a. SOURCE 1: Version table (field change history) ----
    version_filters = {"ref_doctype": DOCTYPE, "docname": ["in", lookup_names]}
    if filters.get("performed_by"):
        version_filters["owner"] = filters.performed_by

    versions = frappe.get_all(
        "Version",
        filters=version_filters,
        fields=["docname", "creation", "data"],
        order_by="creation asc",
    )

    for v in versions:
        try:
            changes = frappe.parse_json(v.data or "{}")
        except Exception:
            continue

        for row in changes.get("changed", []):
            if len(row) < 3 or row[0] != "status":
                continue
            record(v.docname, row[2], getdate(v.creation))

    # ---- 2b. SOURCE 2: Workflow comments (timeline entries) ----
    comment_filters = {
        "reference_doctype": DOCTYPE,
        "reference_name": ["in", lookup_names],
        "comment_type": "Workflow",
    }
    if filters.get("performed_by"):
        comment_filters["owner"] = filters.performed_by

    comments = frappe.get_all(
        "Comment",
        filters=comment_filters,
        fields=["reference_name", "creation", "content"],
        order_by="creation asc",
    )

    for cm in comments:
        status_name = strip_html(cm.content or "").strip()
        col = STATUS_TO_COLUMN.get(status_name)

        # only add if Version data did not already give a date for this column
        if col and col in history.get(cm.reference_name, {}):
            continue

        record(cm.reference_name, status_name, getdate(cm.creation))

    # ---- 3. one row per collection ----
    data = []
    for c in collections:
        own = history.get(c.name, {})
        parent_hist = history.get(c.parent_sample, {}) if c.parent_sample else {}

        # own history first, then fill gaps from the parent's history
        h = {}
        for col in COLUMNS:
            h[col] = own.get(col) or parent_hist.get(col)

        # LAST RESORT (approximate): sample is currently in a state that belongs
        # to a column, but no date was found anywhere.
        current_col = STATUS_TO_COLUMN.get(c.status)
        if current_col and not h.get(current_col):
            parent = parent_info.get(c.parent_sample) if c.parent_sample else None

            if parent and STATUS_TO_COLUMN.get(parent.status) == current_col:
                h[current_col] = getdate(parent.modified)   # child copies parent's state
            else:
                h[current_col] = getdate(c.modified)

        assigned_for_test = (
            c.assigned_to_ra__date
            or ra_fallback.get(c.name)
            or ra_fallback.get(c.parent_sample)
        )

        data.append({
            "collection_id": c.name,
            "current_status": c.status or "",
            "received_in_lab": c.assigned_to_lab_date,
            "assigned_for_test": assigned_for_test,
            "test_completed": h.get("test_completed"),
            "result_published": h.get("result_published"),
            "sample_transferred": h.get("sample_transferred"),
            "sample_returned": h.get("sample_returned"),
            "sample_rejected": h.get("sample_rejected"),
        })

    return data