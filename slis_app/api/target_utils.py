# slis_app/api/target_utils.py
# Shared helpers for Monthly Target / Research Assistant Target Settings / dashboard.
import frappe
from frappe.utils import cint

MONTHLY_TARGET = "Monthly Target"
LAB_TARGET = "Lab Target"
RA_SETTINGS = "Research Assistant Target Settings"

# ---- Field names on "Monthly Target" (change here if yours differ) ----
FY_FIELD = "financial_year"
PROFILE_FIELD = "profile_sample_count"
OTHER_FIELD = "other_sample_count"
PER_RA_FIELD = "test_per_ra"

# ---- Field names on the "Lab Target" child table ----
LAB_FIELD = "lab_name"
RA_COUNT_FIELD = "ra_count"
TARGET_FIELD = "monthly_target"


def get_lab_table_fieldname():
    """Fieldname of the child table on Monthly Target that holds Lab Target rows."""
    for df in frappe.get_meta(MONTHLY_TARGET).get_table_fields():
        if df.options == LAB_TARGET:
            return df.fieldname
    return None


def get_monthly_target_doc(on_date):
    """The Monthly Target for the Fiscal Year that contains `on_date` (latest if several)."""
    fiscal_years = frappe.get_all(
        "Fiscal Year",
        filters={"year_start_date": ["<=", on_date], "year_end_date": [">=", on_date]},
        pluck="name",
    )
    if not fiscal_years:
        return None
    names = frappe.get_all(
        MONTHLY_TARGET,
        filters={FY_FIELD: ["in", fiscal_years]},
        order_by="modified desc",
        limit=1,
        pluck="name",
    )
    return frappe.get_doc(MONTHLY_TARGET, names[0]) if names else None


def get_per_ra_targets(on_date):
    """(profile_target, other_target) per RA per month for the FY containing on_date."""
    doc = get_monthly_target_doc(on_date)
    if not doc:
        return 0, 0
    return cint(doc.get(PROFILE_FIELD)), cint(doc.get(OTHER_FIELD))


def get_monthly_target_summary(selected_year):
    """
    Dashboard helper. selected_year = year in which the FY starts (2026 -> FY 2026-27).
    Returns None when no Monthly Target exists, else:
      {"name", "profile", "other", "per_ra", "labs": {lab: {"ra_count", "monthly_target"}}}
    """
    doc = get_monthly_target_doc(f"{int(selected_year)}-04-01")
    if not doc:
        return None

    profile, other = cint(doc.get(PROFILE_FIELD)), cint(doc.get(OTHER_FIELD))
    per_ra = profile + other

    labs = {}
    table = get_lab_table_fieldname()
    for row in (doc.get(table) or []) if table else []:
        lab = row.get(LAB_FIELD)
        if not lab:
            continue
        ra_count = cint(row.get(RA_COUNT_FIELD))
        monthly = cint(row.get(TARGET_FIELD)) or per_ra * ra_count
        entry = labs.setdefault(lab, {"ra_count": 0, "monthly_target": 0})
        entry["ra_count"] += ra_count
        entry["monthly_target"] += monthly

    return {"name": doc.name, "profile": profile, "other": other, "per_ra": per_ra, "labs": labs}