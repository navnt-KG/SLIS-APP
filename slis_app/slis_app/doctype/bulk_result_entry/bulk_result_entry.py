# import frappe
# import json
# from frappe.model.document import Document


# class BulkResultEntry(Document):
#     def on_update(self):

#         # Build sample_id -> values_json lookup
#         bulk_by_sample_id = {}

#         for bulk_row in self.sample_data or []:
#             if not bulk_row.sample_id:
#                 continue

#             bulk_by_sample_id[bulk_row.sample_id] = bulk_row.values_json

#         if not bulk_by_sample_id:
#             return

#         # Find Sample Data rows having the same sample_id
#         # and belonging to Soil Test Result
#         matching_rows = frappe.get_all(
#             "Sample Data",
#             filters={
#                 "sample_id": ["in", list(bulk_by_sample_id.keys())],
#                 "parenttype": "Soil Test Result",
#                 "parentfield": "test_sample_data"
#             },
#             fields=[
#                 "parent",
#                 "sample_id"
#             ]
#         )

#         if not matching_rows:
#             return

#         # Get unique Soil Test Result documents
#         parent_names = list(
#             set(row.parent for row in matching_rows if row.parent)
#         )

#         for parent_name in parent_names:

#             soil_test_result = frappe.get_doc(
#                 "Soil Test Result",
#                 parent_name
#             )

#             updated = False

#             for test_row in soil_test_result.test_sample_data or []:

#                 if not test_row.sample_id:
#                     continue

#                 if test_row.sample_id not in bulk_by_sample_id:
#                     continue

#                 raw_values = bulk_by_sample_id.get(
#                     test_row.sample_id
#                 )

#                 new_json = build_values_json(
#                     raw_values,
#                     test_row.sample_id
#                 )

#                 if new_json is None:
#                     continue

#                 # Update only when value changed
#                 if test_row.values_json != new_json:

#                     test_row.values_json = new_json

#                     updated = True

#             if updated:

#                 soil_test_result.flags.ignore_permissions = True

#                 soil_test_result.save(
#                     ignore_permissions=True
#                 )


# def build_values_json(raw_values, sample_id):

#     try:

#         bulk_data = json.loads(
#             raw_values or "{}"
#         )

#     except (TypeError, ValueError):

#         frappe.log_error(
#             message=(
#                 "Invalid JSON in Bulk Result Entry\n"
#                 f"Sample ID: {sample_id}\n"
#                 f"Value: {raw_values}"
#             ),
#             title="Bulk Result Entry Invalid JSON"
#         )

#         return None

#     final_data = {}

#     for test_name, test_value in bulk_data.items():



#         if isinstance(test_value, dict):

#             if "result" in test_value:

#                 final_data[test_name] = (
#                     test_value["result"]
#                 )

#             else:

#                 # Keep existing simple value if available
#                 # instead of creating a false zero value
#                 continue

#         else:

#             final_data[test_name] = test_value

#     return json.dumps(final_data)




# import frappe
# import json
# import re
# from frappe.model.document import Document


# def is_profile_sample(sample_id, depth=None):
#     return bool(depth) or bool(
#         re.search(r"\(\d+/\d+\)$", str(sample_id or "").strip())
#     )


# class BulkResultEntry(Document):
#     def on_update(self):
#         bulk_by_sample_id = {}

#         for bulk_row in self.sample_data or []:
#             if not bulk_row.sample_id:
#                 continue

#             bulk_by_sample_id[bulk_row.sample_id] = {
#                 "values_json": bulk_row.values_json,
#                 "latitude": bulk_row.latitude,
#                 "longitude": bulk_row.longitude,
#                 "depth": bulk_row.depth,
#             }

#         if not bulk_by_sample_id:
#             return

#         matching_rows = frappe.get_all(
#             "Sample Data",
#             filters={
#                 "sample_id": ["in", list(bulk_by_sample_id.keys())],
#                 "parenttype": "Soil Test Result",
#                 "parentfield": "test_sample_data",
#             },
#             fields=["parent", "sample_id"],
#         )

#         if not matching_rows:
#             return

#         parent_names = list(set(row.parent for row in matching_rows if row.parent))

#         for parent_name in parent_names:
#             soil_test_result = frappe.get_doc("Soil Test Result", parent_name)
#             updated = False

#             for test_row in soil_test_result.test_sample_data or []:
#                 if not test_row.sample_id:
#                     continue

#                 bulk_data = bulk_by_sample_id.get(test_row.sample_id)
#                 if not bulk_data:
#                     continue

#                 new_json = build_values_json(
#                     bulk_data.get("values_json"), test_row.sample_id
#                 )
#                 if new_json is not None and test_row.values_json != new_json:
#                     test_row.values_json = new_json
#                     updated = True

#                 for fieldname in ("latitude", "longitude"):
#                     new_value = bulk_data.get(fieldname)
#                     if (
#                         new_value not in (None, "")
#                         and getattr(test_row, fieldname, None) != new_value
#                     ):
#                         setattr(test_row, fieldname, new_value)
#                         updated = True

#                 depth = bulk_data.get("depth")
#                 if is_profile_sample(test_row.sample_id, depth):
#                     if (
#                         depth not in (None, "")
#                         and getattr(test_row, "depth", None) != depth
#                     ):
#                         test_row.depth = depth
#                         updated = True
#                 elif getattr(test_row, "depth", None):
#                     test_row.depth = None
#                     updated = True

#             if updated:
#                 soil_test_result.flags.ignore_permissions = True
#                 soil_test_result.save(ignore_permissions=True)


# def build_values_json(raw_values, sample_id):
#     try:
#         bulk_data = json.loads(raw_values or "{}")
#     except (TypeError, ValueError):
#         frappe.log_error(
#             message=(
#                 "Invalid JSON in Bulk Result Entry\n"
#                 f"Sample ID: {sample_id}\n"
#                 f"Value: {raw_values}"
#             ),
#             title="Bulk Result Entry Invalid JSON",
#         )
#         return None

#     final_data = {}
#     for test_name, test_value in bulk_data.items():
#         if isinstance(test_value, dict):
#             if "result" in test_value:
#                 final_data[test_name] = test_value["result"]
#             else:
#                 continue
#         else:
#             final_data[test_name] = test_value

#     return json.dumps(final_data)



import frappe
import json
import re
from frappe.model.document import Document


# ============================================================
# PROFILE SAMPLE CHECK
# ============================================================

def is_profile_sample(sample_id, depth=None):

    return bool(depth) or bool(
        re.search(r"\(\d+/\d+\)$", str(sample_id or "").strip())
    )


# ============================================================
# BULK RESULT ENTRY
# ============================================================

class BulkResultEntry(Document):

    def on_update(self):

        bulk_by_sample_id = {}

        # ----------------------------------------------------
        # COLLECT BULK RESULT DATA
        # ----------------------------------------------------

        for bulk_row in self.sample_data or []:

            if not bulk_row.sample_id:
                continue

            bulk_by_sample_id[bulk_row.sample_id] = {
                "row_name": bulk_row.name,
                "values_json": bulk_row.values_json,
                "latitude": bulk_row.latitude,
                "longitude": bulk_row.longitude,
                "reference_name": getattr(
                    bulk_row, "reference_name", None
                ),
                "depth": bulk_row.depth,
            }

        if not bulk_by_sample_id:
            return

        # ----------------------------------------------------
        # FIND MATCHING SOIL TEST RESULT RECORDS
        # ----------------------------------------------------

        matching_rows = frappe.get_all(
            "Sample Data",
            filters={
                "sample_id": ["in", list(bulk_by_sample_id.keys())],
                "parenttype": "Soil Test Result",
                "parentfield": "test_sample_data",
            },
            fields=["parent", "sample_id"],
        )

        if not matching_rows:
            return

        parent_names = list(
            set(row.parent for row in matching_rows if row.parent)
        )

        # ----------------------------------------------------
        # UPDATE EACH SOIL TEST RESULT
        # ----------------------------------------------------

        for parent_name in parent_names:

            soil_test_result = frappe.get_doc(
                "Soil Test Result",
                parent_name
            )

            updated = False

            for test_row in soil_test_result.test_sample_data or []:

                if not test_row.sample_id:
                    continue

                bulk_data = bulk_by_sample_id.get(
                    test_row.sample_id
                )

                if not bulk_data:
                    continue

                # ==================================================
                # REFERENCE NAME SYNCHRONIZATION
                # ==================================================

                bulk_reference_name = bulk_data.get(
                    "reference_name"
                )

                existing_reference_name = getattr(
                    test_row,
                    "reference_name",
                    None
                )

                # --------------------------------------------------
                # STEP 1:
                # If Bulk Result Entry Reference Name is empty,
                # retrieve it from Soil Test Result.
                # --------------------------------------------------

                if (
                    bulk_reference_name in (None, "")
                    and existing_reference_name not in (None, "")
                ):

                    bulk_reference_name = existing_reference_name

                    bulk_data["reference_name"] = (
                        existing_reference_name
                    )

                    # Update Bulk Result Entry child row
                    # without triggering another document save.

                    frappe.db.set_value(
                        "Sample Data",
                        bulk_data["row_name"],
                        "reference_name",
                        existing_reference_name,
                        update_modified=False
                    )

                # --------------------------------------------------
                # STEP 2:
                # Update Soil Test Result Reference Name
                # when Bulk Result Entry contains a value.
                # --------------------------------------------------

                if (
                    bulk_reference_name not in (None, "")
                    and existing_reference_name != bulk_reference_name
                ):

                    test_row.reference_name = bulk_reference_name

                    updated = True

                # ==================================================
                # UPDATE TEST VALUES
                # ==================================================

                new_json = build_values_json(
                    bulk_data.get("values_json"),
                    test_row.sample_id
                )

                if (
                    new_json is not None
                    and test_row.values_json != new_json
                ):

                    test_row.values_json = new_json

                    updated = True

                # ==================================================
                # UPDATE LATITUDE AND LONGITUDE
                # ==================================================

                for fieldname in (
                    "latitude",
                    "longitude",
                ):

                    new_value = bulk_data.get(fieldname)

                    if (
                        new_value not in (None, "")
                        and getattr(test_row, fieldname, None) != new_value
                    ):

                        setattr(
                            test_row,
                            fieldname,
                            new_value
                        )

                        updated = True

                # ==================================================
                # UPDATE DEPTH FOR PROFILE SAMPLES
                # ==================================================

                depth = bulk_data.get("depth")

                if is_profile_sample(
                    test_row.sample_id,
                    depth
                ):

                    if (
                        depth not in (None, "")
                        and getattr(test_row, "depth", None) != depth
                    ):

                        test_row.depth = depth

                        updated = True

                elif getattr(test_row, "depth", None):

                    test_row.depth = None

                    updated = True

            # ----------------------------------------------------
            # SAVE SOIL TEST RESULT
            # ----------------------------------------------------

            if updated:

                soil_test_result.flags.ignore_permissions = True

                soil_test_result.save(ignore_permissions=True)


# ============================================================
# BUILD VALUES JSON
# ============================================================

def build_values_json(raw_values, sample_id):

    try:

        bulk_data = json.loads(raw_values or "{}")

    except (TypeError, ValueError):

        frappe.log_error(
            message=(
                "Invalid JSON in Bulk Result Entry\n"
                f"Sample ID: {sample_id}\n"
                f"Value: {raw_values}"
            ),
            title="Bulk Result Entry Invalid JSON",
        )

        return None

    final_data = {}

    for test_name, test_value in bulk_data.items():

        if isinstance(test_value, dict):

            if "result" in test_value:

                final_data[test_name] = test_value["result"]

            else:

                continue

        else:

            final_data[test_name] = test_value

    return json.dumps(final_data)
