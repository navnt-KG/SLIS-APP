# # Copyright (c) 2026, navaneeth and contributors
# # For license information, please see license.txt
# import re

# import frappe
# from frappe.model.document import Document
# from frappe.utils import today


# class DepartmentSampleCoverLetter(Document):
#     pass


# @frappe.whitelist()
# def generate_cover_letter(collection_name):

#     # Prevent duplicate cover letters
#     existing = frappe.db.exists(
#         "Department Sample Cover Letter",
#         {
#             "department_sample_collection": collection_name
#         }
#     )

#     if existing:
#         return existing

#     # Get Soil Sample Collection
#     collection = frappe.get_doc(
#         "Soil Sample Collection",
#         collection_name
#     )

#     # Create Cover Letter
#     cover = frappe.new_doc(
#         "Department Sample Cover Letter"
#     )

#     cover.cover_letter_date = today()
#     cover.department_sample_collection = collection.name
#     cover.district_office = collection.district_office_name

#     # Copy Sample IDs
#     for row in collection.sample_data:

#         # For profile samples, include only child samples (those with brackets)
#         if collection.enable_profile_sample:
#             if "(" not in (row.sample_id or ""):
#                 continue

#         cover.append(
#             "samples",
#             {
#                 "sample_id": row.sample_id,
#                 "lab_code": row.lab_code,
#             },
#         )

#     cover.insert(ignore_permissions=True)
#     frappe.db.commit()

#     return cover.name







# Copyright (c) 2026, navaneeth and contributors
# For license information, please see license.txt

import re

import frappe
from frappe.model.document import Document
from frappe.utils import today


class DepartmentSampleCoverLetter(Document):
    pass


def _get_cover_rows(collection):
    """Rows to show on the cover letter."""
    rows = collection.sample_data or []

    # Profile child rows look like "SAMPLE/ID (1/2)"
    profile_rows = [
        r for r in rows
        if re.search(r"\(\d+/\d+\)\s*$", (r.sample_id or "").strip())
    ]

    # Use only child rows if profile samples were really generated,
    # otherwise fall back to all rows.
    if collection.enable_profile_sample and profile_rows:
        return profile_rows

    return rows


def _fill_samples(cover, collection):
    """Clear and refill the Samples table of the cover letter."""
    cover.set("samples", [])

    for row in _get_cover_rows(collection):
        cover.append(
            "samples",
            {
                "sample_id": row.sample_id,
                "lab_code": row.lab_code,
            },
        )


@frappe.whitelist()
def generate_cover_letter(collection_name):

    collection = frappe.get_doc("Soil Sample Collection", collection_name)

    # Nothing saved yet: tell the user instead of creating an empty letter
    if not collection.sample_data:
        frappe.throw(
            "No sample data found. Please click Save Table Data "
            "before generating the cover letter."
        )

    # Existing cover letter for this collection
    existing = frappe.db.exists(
        "Department Sample Cover Letter",
        {"department_sample_collection": collection_name},
    )

    if existing:
        cover = frappe.get_doc("Department Sample Cover Letter", existing)

        # Refill only if it is empty and still editable
        if not cover.samples and cover.docstatus == 0:
            _fill_samples(cover, collection)
            cover.save(ignore_permissions=True)
            frappe.db.commit()

        return cover.name

    # New cover letter
    cover = frappe.new_doc("Department Sample Cover Letter")

    cover.cover_letter_date = today()
    cover.department_sample_collection = collection.name
    cover.district_office = collection.district_office_name

    _fill_samples(cover, collection)

    cover.insert(ignore_permissions=True)
    frappe.db.commit()

    return cover.name