# Copyright (c) 2026, navaneeth and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import getdate


REPORT_NAME = "Campaign, District, Block & Panchayath Wise Samples Report"

# Keep these values aligned with the actual workflow statuses in Soil Sample Collection.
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
            "fieldname": "campaign",
            "label": _("Campaign"),
            "fieldtype": "Data",
            "width": 200,
        },
        {
            "fieldname": "district",
            "label": _("District"),
            "fieldtype": "Link",
            "options": "District",
            "width": 150,
        },
        {
            "fieldname": "block",
            "label": _("Block"),
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "fieldname": "panchayath",
            "label": _("Panchayath"),
            "fieldtype": "Data",
            "width": 180,
        },
        {
            "fieldname": "samples_received",
            "label": _("Samples Received"),
            "fieldtype": "Int",
            "width": 130,
        },
        {
            "fieldname": "samples_tested",
            "label": _("Samples Tested"),
            "fieldtype": "Int",
            "width": 120,
        },
        {
            "fieldname": "results_published",
            "label": _("Results Published"),
            "fieldtype": "Int",
            "width": 130,
        },
        {
            "fieldname": "pending_samples",
            "label": _("Pending Samples"),
            "fieldtype": "Int",
            "width": 120,
        },
    ]



def get_report_data(filters):
    conditions = ["1 = 1"]
    values = []

    # Date filters
    if filters.get("from_date"):
        conditions.append(
            "DATE(COALESCE(ssc.assigned_to_lab_date, ssc.creation)) >= %s"
        )
        values.append(getdate(filters.from_date))

    if filters.get("to_date"):
        conditions.append(
            "DATE(COALESCE(ssc.assigned_to_lab_date, ssc.creation)) <= %s"
        )
        values.append(getdate(filters.to_date))

    # Optional District filter
    if filters.get("district"):
        conditions.append("ssc.district_name = %s")
        values.append(filters.district)

    # Exclude child sample records
    conditions.append("""
        NOT EXISTS (
            SELECT 1
            FROM `tabSoil Sample Collection` child
            WHERE child.parent_sample = ssc.name
        )
    """)

    # Retain existing master/profile sample selection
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

    tested_statuses = [s.lower() for s in TESTED_STATUSES]
    published_statuses = [s.lower() for s in PUBLISHED_STATUSES]
    excluded_statuses = [s.lower() for s in EXCLUDED_FROM_PENDING]

    tested_placeholders = ", ".join(["%s"] * len(tested_statuses))
    published_placeholders = ", ".join(["%s"] * len(published_statuses))
    excluded_placeholders = ", ".join(["%s"] * len(excluded_statuses))

    query = f"""
        SELECT
            cm.name AS campaign_id,
            cm.campaign_name AS campaign,

            ssc.district_name AS district,
            ssc.block_name AS block,
            ssc.panchayath_name AS panchayath,

            COUNT(ssc.name) AS samples_received,

            SUM(
                CASE
                    WHEN LOWER(IFNULL(ssc.status, ''))
                    IN ({tested_placeholders})
                    THEN 1 ELSE 0
                END
            ) AS samples_tested,

            SUM(
                CASE
                    WHEN LOWER(IFNULL(ssc.status, ''))
                    IN ({published_placeholders})
                    THEN 1 ELSE 0
                END
            ) AS results_published,

            SUM(
                CASE
                    WHEN LOWER(IFNULL(ssc.status, ''))
                    NOT IN (
                        {tested_placeholders},
                        {published_placeholders}
                    )
                    AND LOWER(IFNULL(ssc.status, ''))
                    NOT IN ({excluded_placeholders})
                    THEN 1 ELSE 0
                END
            ) AS pending_samples

        FROM `tabCampaign Manager` cm

        INNER JOIN `tabSoil Sample Collection` ssc
            ON ssc.custom_campaign_name = cm.name

        WHERE {where_clause}

        GROUP BY
            cm.name,
            cm.campaign_name,
            ssc.district_name,
            ssc.block_name,
            ssc.panchayath_name

        ORDER BY
            cm.campaign_name,
            ssc.district_name,
            ssc.block_name,
            ssc.panchayath_name
    """

    status_values = (
        tested_statuses
        + published_statuses
        + tested_statuses
        + published_statuses
        + excluded_statuses
    )

    return frappe.db.sql(
        query,
        tuple(status_values + values),
        as_dict=True,
    )



def get_report_summary(data):
    totals = {
        "received": 0,
        "tested": 0,
        "published": 0,
        "pending": 0,
    }

    for row in data:
        totals["received"] += row.samples_received or 0
        totals["tested"] += row.samples_tested or 0
        totals["published"] += row.results_published or 0
        totals["pending"] += row.pending_samples or 0

    return [
        {
            "value": totals["received"],
            "label": _("Samples Received"),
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
            "label": _("Pending Samples"),
            "datatype": "Int",
        },
    ]