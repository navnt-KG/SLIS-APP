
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

    data = get_report_data(base_where, query_filters)

    summary = get_summary(base_where, query_filters)

    report_summary = get_report_summary(summary)

    message = _("Panchayath and scheme-wise sample overview.")

    return columns, data, message, None, report_summary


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
# PANCHAYATH AND SCHEME-WISE DATA
# ---------------------------------------------------------

def get_report_data(base_where, filters):

    query = f"""
        SELECT

            COALESCE(
                NULLIF(ssc.panchayath_name, ''),
                NULLIF(ssc.panchayath, ''),
                'Not Specified'
            ) AS panchayath,

            COALESCE(
                NULLIF(ssc.name_of_type, ''),
                'Not Specified'
            ) AS scheme,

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

        GROUP BY
            panchayath,
            scheme

        ORDER BY
            panchayath ASC,
            scheme ASC
    """

    return frappe.db.sql(
        query,
        filters,
        as_dict=True
    )


# ---------------------------------------------------------
# OVERALL SUMMARY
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
# REPORT COLUMNS
# ---------------------------------------------------------

def get_columns():

    return [

        {
            "fieldname": "panchayath",
            "label": _("Panchayath"),
            "fieldtype": "Data",
            "width": 190
        },

        {
            "fieldname": "scheme",
            "label": _("Scheme"),
            "fieldtype": "Data",
            "width": 200
        },

        {
            "fieldname": "samples_received",
            "label": _("Samples Received"),
            "fieldtype": "Int",
            "width": 145
        },

        {
            "fieldname": "samples_tested",
            "label": _("Samples Tested"),
            "fieldtype": "Int",
            "width": 135
        },

        {
            "fieldname": "results_published",
            "label": _("Results Published"),
            "fieldtype": "Int",
            "width": 155
        },

        {
            "fieldname": "pending_samples",
            "label": _("Pending Samples"),
            "fieldtype": "Int",
            "width": 140
        }

    ]


# ---------------------------------------------------------
# KPI SUMMARY CARDS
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
