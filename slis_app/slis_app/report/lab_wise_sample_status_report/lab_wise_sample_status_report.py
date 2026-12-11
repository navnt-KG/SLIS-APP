
# Copyright (c) 2026, navaneeth and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import getdate


TESTED_STATUSES = [
    "completed",
    "SC Verifying Results",
    "SC Verified Results",
    "AD Verifying Results",
    "AD Verified Results",
    "Ready to Publish",
    "Result Published",
]

PUBLISHED_STATUSES = [
    "Result Published",
]

EXCLUDED_FROM_PENDING = [
    "Draft",
    "Cancelled",
    "Rejected",
]


def execute(filters=None):
    filters = frappe._dict(filters or {})

    columns = get_columns()
    data = get_report_data(filters)
    report_summary = get_report_summary(data)

    return columns, data, None, None, report_summary


def get_columns():
    return [
        {
            "fieldname": "lab",
            "label": _("Laboratory"),
            "fieldtype": "Link",
            "options": "Soil Laboratory",
            "width": 220,
        },
        {
            "fieldname": "samples_sent",
            "label": _("Samples Sent"),
            "fieldtype": "Int",
            "width": 130,
        },
        {
            "fieldname": "samples_tested",
            "label": _("Samples Tested"),
            "fieldtype": "Int",
            "width": 130,
        },
        {
            "fieldname": "results_published",
            "label": _("Results Published"),
            "fieldtype": "Int",
            "width": 140,
        },
        {
            "fieldname": "pending_tests",
            "label": _("Pending Tests"),
            "fieldtype": "Int",
            "width": 130,
        },
    ]


def get_report_data(filters):
    conditions = [
        "IFNULL(ssc.target_lab, '') != ''"
    ]
    values = []

    # Date filters
    if filters.get("from_date"):
        conditions.append("""
            DATE(COALESCE(ssc.assigned_to_lab_date, ssc.creation)) >= %s
        """)
        values.append(getdate(filters.from_date))

    if filters.get("to_date"):
        conditions.append("""
            DATE(COALESCE(ssc.assigned_to_lab_date, ssc.creation)) <= %s
        """)
        values.append(getdate(filters.to_date))

    # Exclude child sample records
    conditions.append("""
        NOT EXISTS (
            SELECT 1
            FROM `tabSoil Sample Collection` child
            WHERE child.parent_sample = ssc.name
        )
    """)

    # Retain the same master/profile sample selection
    # used in the previous reports.
    conditions.append("""
        (
            (
                IFNULL(ssc.is_master_sample, 0) != 1
                AND IFNULL(ssc.master_profile_sample, 0) != 1
            )
            OR IFNULL(ssc.number_of_samples, 0) <= 1
        )
    """)

    where_clause = " AND ".join(conditions)

    tested_statuses = [
        status.lower() for status in TESTED_STATUSES
    ]

    published_statuses = [
        status.lower() for status in PUBLISHED_STATUSES
    ]

    excluded_statuses = [
        status.lower() for status in EXCLUDED_FROM_PENDING
    ]

    tested_placeholders = ", ".join(
        ["%s"] * len(tested_statuses)
    )

    published_placeholders = ", ".join(
        ["%s"] * len(published_statuses)
    )

    pending_statuses = tested_statuses + excluded_statuses

    pending_placeholders = ", ".join(
        ["%s"] * len(pending_statuses)
    )

    query = f"""
        SELECT
            ssc.target_lab AS lab,

            COUNT(ssc.name) AS samples_sent,

            SUM(
                CASE
                    WHEN LOWER(IFNULL(ssc.status, ''))
                    IN ({tested_placeholders})
                    THEN 1
                    ELSE 0
                END
            ) AS samples_tested,

            SUM(
                CASE
                    WHEN LOWER(IFNULL(ssc.status, ''))
                    IN ({published_placeholders})
                    THEN 1
                    ELSE 0
                END
            ) AS results_published,

            SUM(
                CASE
                    WHEN LOWER(IFNULL(ssc.status, ''))
                    NOT IN ({pending_placeholders})
                    THEN 1
                    ELSE 0
                END
            ) AS pending_tests

        FROM `tabSoil Sample Collection` ssc

        WHERE {where_clause}

        GROUP BY ssc.target_lab

        ORDER BY ssc.target_lab
    """

    status_values = (
        tested_statuses
        + published_statuses
        + pending_statuses
    )

    return frappe.db.sql(
        query,
        tuple(status_values + values),
        as_dict=True,
    )


def get_report_summary(data):
    totals = {
        "sent": 0,
        "tested": 0,
        "published": 0,
        "pending": 0,
    }

    for row in data:
        totals["sent"] += row.samples_sent or 0
        totals["tested"] += row.samples_tested or 0
        totals["published"] += row.results_published or 0
        totals["pending"] += row.pending_tests or 0

    return [
        {
            "value": totals["sent"],
            "label": _("Samples Sent"),
            "datatype": "Int",
        },
        {
            "value": totals["tested"],
            "label": _("Samples Tested"),
            "datatype": "Int",
        },
        {
            "value": totals["published"],
            "label": _("Results Published"),
            "datatype": "Int",
        },
        {
            "value": totals["pending"],
            "label": _("Pending Tests"),
            "datatype": "Int",
        },
    ]
