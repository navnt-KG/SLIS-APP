# import frappe
# import json
# from frappe.model.document import Document
# from frappe.model.naming import make_autoname


# class SoilTestResult(Document):
#     def autoname(self):
#         if frappe.session.user == "Administrator":
#             self.name = make_autoname("ADM-STR-.#####")
#             return

#         lab_map = {
#             "Hi-Tech Soil Analytical Lab WYD": "WYD",
#             "Regional Soil Analytical Laboratory Alappuzha": "ALP",
#             "Regional Soil Analytical Laboratory Kozhikode": "KZK",
#             "Regional Soil Analytical Laboratory Thrissur": "TSR",
#             "Soil and Plant Health Clinic, Kasaragod": "KSD",
#             "Soil and Plant Health Clinic, Pathanamthitta": "PTA",
#             "Central Soil Analytical Lab, Parottukonam": "TVM",
#             "Central Soil Analytical Laboratory, Parottukonam": "TVM",
#         }

#         district_map = {
#             "Trivandrum": "TVM",
#             "Kollam": "KLM",
#             "Pathanamthitta": "PTA",
#             "Alappuzha": "ALP",
#             "Kottayam": "KTM",
#             "Idukki": "IDK",
#             "Ernakulam": "EKM",
#             "Thrissur": "TCR",
#             "Palakkad": "PKD",
#             "Malappuram": "MLP",
#             "Kozhikode": "KKD",
#             "Wayanad": "WYD",
#             "Kannur": "KNR",
#             "Kasaragod": "KAS"
#         }

#         employee = frappe.db.get_value(
#             "Employee",
#             {"user_id": frappe.session.user},
#             ["custom_lab_name", "custom_district_office_name"],
#             as_dict=True
#         )

#         if not employee:
#             frappe.throw(f"User {frappe.session.user} is not linked to an Employee record.")

#         lab_code = None
#         if employee.custom_lab_name:
#             lab_code = lab_map.get(employee.custom_lab_name)
#         if not lab_code and employee.custom_district_office_name:
#             lab_code = district_map.get(employee.custom_district_office_name)

#         if not lab_code:
#             frappe.throw("No valid Lab or District Office found for your Employee record.")

#         self.name = make_autoname(f"STR-{lab_code}-.#####")

#     # def before_print(self, settings=None):
#     #     client_type = self.client_type or ""
#     #     format_map = {
#     #         "Farmer": "PoP Recommendation",
#     #         "Consultancy": "Soil Test Report - Consultancy",
#     #         "Department": "Soil Test Report - Department",
#     #     }
#     #     self.print_format = format_map.get(client_type, "PoP Recommendation")

#     def get_parsed_samples(self):
#         result = []
#         for sample in self.test_sample_data or []:
#             if sample.values_json:
#                 try:
#                     values = json.loads(sample.values_json)
#                     result.append(values)
#                 except Exception:
#                     pass
#         return result

#     # ------------------------------------------------------------------
#     # Shared builder for the print-format tables
#     # ------------------------------------------------------------------
#     def _build_table(self, sample_code_fn, include_depth=False, chunk_size=6):
#         headers = []
#         rows = []

#         for sample in self.test_sample_data or []:
#             if not sample.values_json:
#                 continue

#             try:
#                 results = json.loads(sample.values_json)
#             except Exception:
#                 continue

#             if not isinstance(results, dict):
#                 continue

#             # Union of keys across ALL rows (not just the first one),
#             # so campaign rows with different/extra keys are not lost.
#             for key in results.keys():
#                 if key not in headers:
#                     headers.append(key)

#             row = {
#                 "lab_code": sample.lab_code or "",
#                 "sample_code": sample_code_fn(sample) or "",
#                 "results": results,
#             }

#             if include_depth:
#                 row["depth"] = getattr(sample, "depth", "") or ""

#             rows.append(row)

#         # Split the header list into fixed-size groups (used by chunked
#         # print formats so wide result sets can wrap onto new blocks).
#         header_chunks = [
#             headers[i:i + chunk_size]
#             for i in range(0, len(headers), chunk_size)
#         ]

#         chunks = [
#             {"headers": chunk_headers, "rows": rows}
#             for chunk_headers in header_chunks
#         ]

#         return {
#             "headers": headers,
#             "rows": rows,
#             "chunks": chunks,
#         }

#     def get_department_table(self, chunk_size=6):
#         # Campaign rows may not have sample_id filled, so fall back to
#         # reference_name instead of printing a blank Sample Code.
#         return self._build_table(
#             lambda s: s.sample_id or s.reference_name,
#             include_depth=True,
#             chunk_size=chunk_size,
#         )

#     def get_consultancy_table(self, chunk_size=6):
#         return self._build_table(
#             lambda s: s.reference_name,
#             include_depth=False,
#             chunk_size=chunk_size,
#         )





























import frappe
import json
from frappe.model.document import Document
from frappe.model.naming import make_autoname


# ======================================================================
# NEW: Row-level permission (lab-wise visibility)
# ======================================================================

LAB_CODE_MAP = {
    "Hi-Tech Soil Analytical Lab WYD": "WYD",
    "Regional Soil Analytical Laboratory Alappuzha": "ALP",
    "Regional Soil Analytical Laboratory Kozhikode": "KZK",
    "Regional Soil Analytical Laboratory Thrissur": "TSR",
    "Soil and Plant Health Clinic, Kasaragod": "KSD",
    "Soil and Plant Health Clinic, Pathanamthitta": "PTA",
    "Central Soil Analytical Lab, Parottukonam": "TVM",
    "Central Soil Analytical Laboratory, Parottukonam": "TVM",
}

DISTRICT_CODE_MAP = {
    "Trivandrum": "TVM",
    "Kollam": "KLM",
    "Pathanamthitta": "PTA",
    "Alappuzha": "ALP",
    "Kottayam": "KTM",
    "Idukki": "IDK",
    "Ernakulam": "EKM",
    "Thrissur": "TCR",
    "Palakkad": "PKD",
    "Malappuram": "MLP",
    "Kozhikode": "KKD",
    "Wayanad": "WYD",
    "Kannur": "KNR",
    "Kasaragod": "KAS",
}

# Roles that can see the results of ALL labs
UNRESTRICTED_ROLES = {"System Manager"}


def _is_unrestricted(user):
    return user == "Administrator" or bool(
        UNRESTRICTED_ROLES & set(frappe.get_roles(user))
    )


def get_user_lab_code(user=None):
    """Lab code of the Employee linked to this user (same logic as autoname)."""
    user = user or frappe.session.user

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": user},
        ["custom_lab_name", "custom_district_office_name"],
        as_dict=True,
    )
    if not employee:
        return None

    lab_code = None
    if employee.custom_lab_name:
        lab_code = LAB_CODE_MAP.get(employee.custom_lab_name)
    if not lab_code and employee.custom_district_office_name:
        lab_code = DISTRICT_CODE_MAP.get(employee.custom_district_office_name)

    return lab_code


def get_permission_query_conditions(user=None):
    """Filters list view, reports, link search, frappe.get_list."""
    user = user or frappe.session.user

    if _is_unrestricted(user):
        return ""

    lab_code = get_user_lab_code(user)
    if not lab_code:
        return "1=0"  # no lab mapped -> see nothing

    return "`tabSoil Test Result`.`lab_code_prefix` = {0}".format(
        frappe.db.escape(lab_code)
    )


def has_permission(doc, user=None, permission_type=None):
    """Blocks opening a record of another lab directly by URL."""
    user = user or frappe.session.user

    if _is_unrestricted(user):
        return True

    # Allow creating a new record; the prefix is filled during entry
    if permission_type == "create" or doc.is_new():
        return True

    lab_code = get_user_lab_code(user)
    if not lab_code:
        return False

    return doc.get("lab_code_prefix") == lab_code


# ======================================================================
# EXISTING CODE (unchanged)
# ======================================================================

class SoilTestResult(Document):
    def autoname(self):
        if frappe.session.user == "Administrator":
            self.name = make_autoname("ADM-STR-.#####")
            return

        lab_map = {
            "Hi-Tech Soil Analytical Lab WYD": "WYD",
            "Regional Soil Analytical Laboratory Alappuzha": "ALP",
            "Regional Soil Analytical Laboratory Kozhikode": "KZK",
            "Regional Soil Analytical Laboratory Thrissur": "TSR",
            "Soil and Plant Health Clinic, Kasaragod": "KSD",
            "Soil and Plant Health Clinic, Pathanamthitta": "PTA",
            "Central Soil Analytical Lab, Parottukonam": "TVM",
            "Central Soil Analytical Laboratory, Parottukonam": "TVM",
        }

        district_map = {
            "Trivandrum": "TVM",
            "Kollam": "KLM",
            "Pathanamthitta": "PTA",
            "Alappuzha": "ALP",
            "Kottayam": "KTM",
            "Idukki": "IDK",
            "Ernakulam": "EKM",
            "Thrissur": "TCR",
            "Palakkad": "PKD",
            "Malappuram": "MLP",
            "Kozhikode": "KKD",
            "Wayanad": "WYD",
            "Kannur": "KNR",
            "Kasaragod": "KAS"
        }

        employee = frappe.db.get_value(
            "Employee",
            {"user_id": frappe.session.user},
            ["custom_lab_name", "custom_district_office_name"],
            as_dict=True
        )

        if not employee:
            frappe.throw(f"User {frappe.session.user} is not linked to an Employee record.")

        lab_code = None
        if employee.custom_lab_name:
            lab_code = lab_map.get(employee.custom_lab_name)
        if not lab_code and employee.custom_district_office_name:
            lab_code = district_map.get(employee.custom_district_office_name)

        if not lab_code:
            frappe.throw("No valid Lab or District Office found for your Employee record.")

        self.name = make_autoname(f"STR-{lab_code}-.#####")

    # def before_print(self, settings=None):
    #     client_type = self.client_type or ""
    #     format_map = {
    #         "Farmer": "PoP Recommendation",
    #         "Consultancy": "Soil Test Report - Consultancy",
    #         "Department": "Soil Test Report - Department",
    #     }
    #     self.print_format = format_map.get(client_type, "PoP Recommendation")

    def get_parsed_samples(self):
        result = []
        for sample in self.test_sample_data or []:
            if sample.values_json:
                try:
                    values = json.loads(sample.values_json)
                    result.append(values)
                except Exception:
                    pass
        return result

    def get_aligned_samples(self):
        """One dict per row of test_sample_data, in the same order.
        Rows with no (or invalid) values_json give an empty dict, so
        positions always line up with the rows."""
        result = []
        for sample in self.test_sample_data or []:
            values = {}
            if sample.values_json:
                try:
                    parsed = json.loads(sample.values_json)
                    if isinstance(parsed, dict):
                        values = parsed
                except Exception:
                    pass
            result.append(values)
        return result

    # ------------------------------------------------------------------
    # Shared builder for the print-format tables
    # ------------------------------------------------------------------
    def _build_table(self, sample_code_fn, include_depth=False, chunk_size=6):
        headers = []
        rows = []

        for sample in self.test_sample_data or []:
            if not sample.values_json:
                continue

            try:
                results = json.loads(sample.values_json)
            except Exception:
                continue

            if not isinstance(results, dict):
                continue

            # Union of keys across ALL rows (not just the first one),
            # so campaign rows with different/extra keys are not lost.
            for key in results.keys():
                if key not in headers:
                    headers.append(key)

            row = {
                "lab_code": sample.lab_code or "",
                "sample_code": sample_code_fn(sample) or "",
                "results": results,
            }

            if include_depth:
                row["depth"] = getattr(sample, "depth", "") or ""

            rows.append(row)

        # Split the header list into fixed-size groups (used by chunked
        # print formats so wide result sets can wrap onto new blocks).
        header_chunks = [
            headers[i:i + chunk_size]
            for i in range(0, len(headers), chunk_size)
        ]

        chunks = [
            {"headers": chunk_headers, "rows": rows}
            for chunk_headers in header_chunks
        ]

        return {
            "headers": headers,
            "rows": rows,
            "chunks": chunks,
        }

    def get_department_table(self, chunk_size=6):
        # Campaign rows may not have sample_id filled, so fall back to
        # reference_name instead of printing a blank Sample Code.
        return self._build_table(
            lambda s: s.sample_id or s.reference_name,
            include_depth=True,
            chunk_size=chunk_size,
        )

    def get_consultancy_table(self, chunk_size=6):
        return self._build_table(
            lambda s: s.reference_name,
            include_depth=False,
            chunk_size=chunk_size,
        )
