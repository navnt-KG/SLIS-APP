
import frappe
from frappe import _
from frappe.utils import getdate, today, add_months, cint


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

TESTED_STATUSES = (
    "Test Completed",
    "SC Verifying Results",
    "SC Verified Results",
    "AD Verifying Results",
    "AD Verified Results",
    "Ready to Publish",
    "Result Published"
)

EXCLUDED_FROM_PENDING = (
    "Draft",
    "Cancelled",
    "Rejected"
)


# ---------------------------------------------------------
# MAIN REPORT EXECUTION
# ---------------------------------------------------------

def execute(filters=None):

    filters = frappe._dict(filters or {})

    if not filters.get("district"):
        frappe.throw(_("Please select a District."))

    from_date = getdate(
        filters.get("from_date") or add_months(today(), -11)
    )

    to_date = getdate(
        filters.get("to_date") or today()
    )

    if from_date > to_date:
        frappe.throw(
            _("From Date cannot be greater than To Date.")
        )

    query_filters = {
        "district": filters.district,
        "from_date": from_date,
        "to_date": to_date,
        "tested_statuses": TESTED_STATUSES,
        "excluded_statuses": EXCLUDED_FROM_PENDING
    }

    columns = get_columns()

    base_where = get_base_conditions()

    summary = get_summary(base_where, query_filters)

    monthly_data = get_monthly_data(
        base_where,
        query_filters
    )

    chart = get_chart(monthly_data)

    report_summary = get_report_summary(summary)

    message = _("District-wise sample overview.")

    return columns, monthly_data, message, chart, report_summary


# ---------------------------------------------------------
# BASE CONDITIONS
# ---------------------------------------------------------

def get_base_conditions():

    return """
        ssc.district_name = %(district)s

        AND DATE(
            COALESCE(
                ssc.assigned_to_lab_date,
                ssc.creation
            )
        ) BETWEEN %(from_date)s AND %(to_date)s

        AND NOT EXISTS (
            SELECT 1
            FROM `tabSoil Sample Collection` child
            WHERE child.parent_sample = ssc.name
        )

        AND (
            (
                IFNULL(ssc.is_master_sample, 0) != 1
                AND IFNULL(ssc.master_profile_sample, 0) != 1
            )
            OR IFNULL(ssc.number_of_samples, 0) <= 1
        )
    """


# ---------------------------------------------------------
# KPI SUMMARY
# ---------------------------------------------------------

def get_summary(base_where, filters):

    query = f"""
        SELECT

            COUNT(*) AS samples_received,

            SUM(
                CASE
                    WHEN ssc.status IN %(tested_statuses)s
                    THEN 1
                    ELSE 0
                END
            ) AS samples_tested,

            SUM(
                CASE
                    WHEN ssc.status = 'Result Published'
                    THEN 1
                    ELSE 0
                END
            ) AS results_published,

            SUM(
                CASE
                    WHEN COALESCE(ssc.status, '') NOT IN
                        %(tested_statuses)s
                    AND COALESCE(ssc.status, '') NOT IN
                        %(excluded_statuses)s
                    THEN 1
                    ELSE 0
                END
            ) AS pending_samples

        FROM `tabSoil Sample Collection` ssc

        WHERE {base_where}
    """

    result = frappe.db.sql(
        query,
        filters,
        as_dict=True
    )

    return result[0] if result else {}


# ---------------------------------------------------------
# MONTHLY TREND DATA
# ---------------------------------------------------------

def get_monthly_data(base_where, filters):

    query = f"""
        SELECT

            DATE_FORMAT(
                COALESCE(
                    ssc.assigned_to_lab_date,
                    ssc.creation
                ),
                '%%b %%Y'
            ) AS month,

            DATE_FORMAT(
                COALESCE(
                    ssc.assigned_to_lab_date,
                    ssc.creation
                ),
                '%%Y-%%m'
            ) AS month_sort,

            COUNT(*) AS samples_received,

            SUM(
                CASE
                    WHEN ssc.status IN %(tested_statuses)s
                    THEN 1
                    ELSE 0
                END
            ) AS samples_tested,

            SUM(
                CASE
                    WHEN ssc.status = 'Result Published'
                    THEN 1
                    ELSE 0
                END
            ) AS results_published,

            SUM(
                CASE
                    WHEN COALESCE(ssc.status, '') NOT IN
                        %(tested_statuses)s
                    AND COALESCE(ssc.status, '') NOT IN
                        %(excluded_statuses)s
                    THEN 1
                    ELSE 0
                END
            ) AS pending_samples

        FROM `tabSoil Sample Collection` ssc

        WHERE {base_where}

        GROUP BY month_sort, month

        ORDER BY month_sort ASC
    """

    return frappe.db.sql(
        query,
        filters,
        as_dict=True
    )


# ---------------------------------------------------------
# REPORT COLUMNS
# ---------------------------------------------------------

def get_columns():

    return [

        {
            "fieldname": "month",
            "label": _("Month"),
            "fieldtype": "Data",
            "width": 150
        },

        {
            "fieldname": "samples_received",
            "label": _("Samples Received"),
            "fieldtype": "Int",
            "width": 150
        },

        {
            "fieldname": "samples_tested",
            "label": _("Samples Tested"),
            "fieldtype": "Int",
            "width": 140
        },

        {
            "fieldname": "results_published",
            "label": _("Results Published"),
            "fieldtype": "Int",
            "width": 160
        },

        {
            "fieldname": "pending_samples",
            "label": _("Pending Samples"),
            "fieldtype": "Int",
            "width": 140
        }

    ]


# ---------------------------------------------------------
# CHART
# ---------------------------------------------------------

def get_chart(data):

    labels = [
        row.month for row in data
    ]

    return {
        "data": {
            "labels": labels,

            "datasets": [

                {
                    "name": _("Samples Received"),
                    "values": [
                        cint(row.samples_received)
                        for row in data
                    ]
                },

                {
                    "name": _("Samples Tested"),
                    "values": [
                        cint(row.samples_tested)
                        for row in data
                    ]
                },

                {
                    "name": _("Results Published"),
                    "values": [
                        cint(row.results_published)
                        for row in data
                    ]
                },

                {
                    "name": _("Pending Samples"),
                    "values": [
                        cint(row.pending_samples)
                        for row in data
                    ]
                }

            ]
        },

        "type": "line",

        "height": 300,

        "colors": [
            "#3B82F6",
            "#10B981",
            "#8B5CF6",
            "#F59E0B"
        ]
    }


# ---------------------------------------------------------
# KPI CARDS
# ---------------------------------------------------------

def get_report_summary(summary):

    return [

        {
            "value": cint(summary.get("samples_received")),
            "label": _("Samples Received"),
            "datatype": "Int",
            "indicator": "Blue"
        },

        {
            "value": cint(summary.get("samples_tested")),
            "label": _("Samples Tested"),
            "datatype": "Int",
            "indicator": "Green"
        },

        {
            "value": cint(summary.get("results_published")),
            "label": _("Results Published"),
            "datatype": "Int",
            "indicator": "Green"
        },

        {
            "value": cint(summary.get("pending_samples")),
            "label": _("Pending Samples"),
            "datatype": "Int",
            "indicator": "Orange"
        }

    ]
