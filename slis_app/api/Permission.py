# import frappe

# def sample_permission_query(user=None):
#     user = user or frappe.session.user
#     roles = frappe.get_roles(user)

#     # ADMIN / MD - Full access
#     if user == "Administrator" or "slis_admin" in roles:
#         return ""

#     # Employee details fetch cheyyunnu
#     employee = frappe.db.get_value(
#         "Employee",
#         {"user_id": user},
#         ["employment_type", "custom_lab_name", "custom_district_office_name"],
#         as_dict=True
#     )

#     if not employee:
#         return f"`tabSoil Sample Collection`.owner = '{user}'"

#     conditions = []

#     # =====================================================
#     # COMMON FINAL STATUSES - ALL ROLES
#     # =====================================================
#     common_status_condition = (
#         "status IN ("
#         "'Test Completed', "
#         "'Ready to Publish', "
#         "'Result Published', "
#         "'SC Verified Results'"
#         ")"
#     )

#     # =====================================================
#     # SOIL INTAKER L1 / SOIL TESTER L1
#     # ONLY OWN CREATED + ASSIGNED SAMPLES, PLUS (for Soil
#     # Intaker L1 only) Farmer/Consultancy samples that have
#     # reached the final stages, lab-wise.
#     # =====================================================
#     if "Soil Intaker L1" in roles or "Soil Tester L1" in roles:

#         base_condition = (
#             f"`tabSoil Sample Collection`.owner = '{user}' "
#             f"OR `tabSoil Sample Collection`.`_assign` LIKE '%%\"{user}\"%%'"
#         )

#         extra_condition = ""
#         if "Soil Intaker L1" in roles and employee.custom_lab_name:
#             extra_condition = (
#                 f" OR (client_type IN ('Farmer', 'Consultancy') "
#                 f"AND employee_type = 'Lab' "
#                 f"AND lab_name = '{employee.custom_lab_name}' "
#                 f"AND status IN ("
#                 f"'Test Completed', "
#                 f"'Ready to Publish', "
#                 f"'Result Published', "
#                 f"'SC Verified Results'"
#                 f"))"
#             )

#         return (
#             f"({base_condition}"
#             f"{extra_condition}"
#             f" OR {common_status_condition})"
#         )

#     # =====================================================
#     # SOIL INTAKER L3
#     # ONLY ASSIGNED SAMPLES
#     # =====================================================
#     if "Soil Intaker L3" in roles:
#         return (
#             f"(`tabSoil Sample Collection`.`_assign` LIKE '%%\"{user}\"%%' "
#             f"OR {common_status_condition})"
#         )

#     # DISTRICT OFFICE
#     if employee.employment_type == "District Office":
#         conditions.append("(client_type = 'Department')")

#     # BASIC PERMISSIONS
#     conditions.append(
#         f"`tabSoil Sample Collection`.owner = '{user}'"
#     )

#     conditions.append(
#         f"(`tabSoil Sample Collection`.`_assign` LIKE '%%\"{user}\"%%')"
#     )

#     # =====================================================
#     # COMMON FINAL STATUSES - ALL OTHER ROLES
#     # =====================================================
#     conditions.append(
#         f"({common_status_condition})"
#     )

#     # PSC OFFICER
#     if "slis_admin" in roles or "PSC Officer" in roles:
#         conditions.append(
#             "("
#             "employee_type = 'Lab' "
#             "OR (client_type = 'Department' "
#             "AND status IN ('With PSC Officer', 'Returned to PSC Officer (Overload)'))"
#             ")"
#         )

#     # ASSISTANT DIRECTOR
#     if "Soil Intaker L2" in roles and employee.custom_district_office_name:
#         conditions.append(
#             f"(employee_type = 'District Office' "
#             f"AND district_office_name = '{employee.custom_district_office_name}')"
#         )

#     # SENIOR CHEMIST
#     if "Soil Intaker L2" in roles and employee.custom_lab_name:
#         conditions.append(
#             f"(client_type = 'Department' "
#             f"AND target_lab = '{employee.custom_lab_name}' "
#             f"AND status IN ("
#             f"'With Senior Chemist', "
#             f"'With Research Assistant', "
#             f"'Transferred', "
#             f"'Returned', "
#             f"'completed', "
#             f"'SC Verifying Results', "
#             f"'Test Completed', "
#             f"'Under Lab Verification', "
#             f"'cancelled',"
#             f"'rejected',"
#             f"'sc verified results', "
#             f"'Ready to Publish', "
#             f"'Result Published'"
#             f"))"
#         )
    
#     # =====================================================
#     # SOIL INTAKER L2 - AD VERIFICATION
#     # All Soil Intaker L2 users can see Department samples
#     # at AD verification stage
#     # =====================================================
#     if "Soil Intaker L2" in roles:
#         conditions.append(
#             "(client_type = 'Department' "
#             "AND status IN ("
#             "'AD Verifying Results', "
#             "'AD Verified Results'"
#             "))"
#         )

#     # =====================================================
#     # NEW: SC VERIFICATION STAGE (Department) - EXPLICIT
#     # Soil Intaker L2 whose own lab matches target_lab should
#     # see samples currently at SC Verifying Results / Under
#     # Lab Verification.
#     # =====================================================
#     if "Soil Intaker L2" in roles and employee.custom_lab_name:
#         conditions.append(
#             f"(client_type = 'Department' "
#             f"AND target_lab = '{employee.custom_lab_name}' "
#             f"AND status IN ('SC Verifying Results', 'Under Lab Verification', "
#             f"'rejected', 'Test Completed', 'ready to publish', "
#             f"'Result Published', 'SC Verified Results', "
#             f"'AD Verified Results', 'AD Verifying Results'))"
#         )

#     # =====================================================
#     # NEW: RESULT-VERIFICATION STAGE ROUTES BACK TO THE
#     # ORIGINATING DISTRICT OFFICE (Department only).
#     # Once status reaches one of these, the sample belongs
#     # with the Assistant Director (Soil Intaker L2) of the
#     # district office it originally came from.
#     # =====================================================
#     if "Soil Intaker L2" in roles and employee.custom_district_office_name:
#         conditions.append(
#             f"(client_type = 'Department' "
#             f"AND employee_type = 'District Office' "
#             f"AND district_office_name = '{employee.custom_district_office_name}' "
#             f"AND status IN ("
#             f"'SC Verified Results', "
#             f"'AD Verified Results', "
#             f"'AD Verifying Results'"
#             f"))"
#         )

#     # =====================================================
#     # NOTE: Farmer/Consultancy final stages
#     # =====================================================

#     # FARMER / CONSULTANCY
#     if employee.custom_lab_name and employee.employment_type != "District Office":
#         conditions.append(
#             f"(client_type IN ('Farmer', 'Consultancy') "
#             f"AND lab_name = '{employee.custom_lab_name}')"
#         )

#     if conditions:
#         return f"({' OR '.join(set(conditions))})"

#     return ""


# def employee_permission_query(user=None):
#     user = user or frappe.session.user
#     roles = frappe.get_roles(user)

#     # ADMIN / MD - Full access
#     if user == "Administrator" or "slis_admin" in roles:
#         return ""

#     # Soil Intaker L2 - Senior Chemist (lab) and Assistant Director (district office)
#     if "Soil Intaker L2" in roles:
#         employee = frappe.db.get_value(
#             "Employee",
#             {"user_id": user},
#             ["custom_lab_name", "custom_district_office_name"],
#             as_dict=True,
#         )

#         if not employee:
#             return "1=0"

#         conditions = [f"`tabEmployee`.`user_id` = {frappe.db.escape(user)}"]

#         if employee.custom_lab_name:
#             conditions.append(
#                 f"`tabEmployee`.`custom_lab_name` = {frappe.db.escape(employee.custom_lab_name)}"
#             )

#         if employee.custom_district_office_name:
#             conditions.append(
#                 f"`tabEmployee`.`custom_district_office_name` = {frappe.db.escape(employee.custom_district_office_name)}"
#             )

#         return "(" + " OR ".join(conditions) + ")"

#     # Other roles are not restricted by this query
#     return ""






























# import frappe

# # Roles that, if the user also has them, remove the "own records only" restriction
# INTAKER_EXEMPT_ROLES = {"System Manager"}


# def _is_lab_intaker(user):
#     """True if user has Soil Intaker L1 AND Employee.employment_type == 'Lab'."""
#     if user == "Administrator":
#         return False

#     roles = set(frappe.get_roles(user))
#     if "Soil Intaker L1" not in roles or roles & INTAKER_EXEMPT_ROLES:
#         return False

#     employment_type = frappe.db.get_value(
#         "Employee", {"user_id": user}, "employment_type"
#     )
#     return employment_type == "Lab"


# def get_intaker_condition(user=None):
#     """Returns an SQL condition string for restricted users, else None."""
#     user = user or frappe.session.user
#     if not _is_lab_intaker(user):
#         return None

#     # _assign holds a JSON list like ["a@b.com", "c@d.com"]
#     # frappe.db.escape() handles the % escaping itself
#     pattern = '%"{0}"%'.format(user)
#     return "`tabSoil Sample Collection`.`_assign` LIKE {0}".format(
#         frappe.db.escape(pattern)
#     )


# def has_sample_permission(doc, user=None, permission_type=None):
#     """Blocks opening someone else's record directly by URL."""
#     user = user or frappe.session.user
#     if not _is_lab_intaker(user):
#         return True

#     # Allow creating new records
#     if permission_type == "create" or doc.is_new():
#         return True

#     assigned = frappe.parse_json(doc.get("_assign") or "[]")
#     return user in assigned


# def sample_permission_query(user=None):
#     user = user or frappe.session.user
#     roles = frappe.get_roles(user)

#     # ADMIN / MD - Full access
#     if user == "Administrator" or "slis_admin" in roles:
#         return ""

#     # =====================================================
#     # NEW: Lab employees with Soil Intaker L1 see ONLY the
#     # records assigned to them
#     # =====================================================
#     intaker_condition = get_intaker_condition(user)
#     if intaker_condition:
#         return intaker_condition

#     # Employee details fetch cheyyunnu
#     employee = frappe.db.get_value(
#         "Employee",
#         {"user_id": user},
#         ["employment_type", "custom_lab_name", "custom_district_office_name"],
#         as_dict=True
#     )

#     if not employee:
#         return f"`tabSoil Sample Collection`.owner = '{user}'"

#     conditions = []

#     # =====================================================
#     # COMMON FINAL STATUSES - ALL ROLES
#     # =====================================================
#     common_status_condition = (
#         "status IN ("
#         "'Test Completed', "
#         "'Ready to Publish', "
#         "'Result Published', "
#         "'SC Verified Results'"
#         ")"
#     )

#     # =====================================================
#     # SOIL INTAKER L1 / SOIL TESTER L1
#     # ONLY OWN CREATED + ASSIGNED SAMPLES, PLUS (for Soil
#     # Intaker L1 only) Farmer/Consultancy samples that have
#     # reached the final stages, lab-wise.
#     # =====================================================
#     if "Soil Intaker L1" in roles or "Soil Tester L1" in roles:

#         base_condition = (
#             f"`tabSoil Sample Collection`.owner = '{user}' "
#             f"OR `tabSoil Sample Collection`.`_assign` LIKE '%%\"{user}\"%%'"
#         )

#         extra_condition = ""
#         if "Soil Intaker L1" in roles and employee.custom_lab_name:
#             extra_condition = (
#                 f" OR (client_type IN ('Farmer', 'Consultancy') "
#                 f"AND employee_type = 'Lab' "
#                 f"AND lab_name = '{employee.custom_lab_name}' "
#                 f"AND status IN ("
#                 f"'Test Completed', "
#                 f"'Ready to Publish', "
#                 f"'Result Published', "
#                 f"'SC Verified Results'"
#                 f"))"
#             )

#         return (
#             f"({base_condition}"
#             f"{extra_condition}"
#             f" OR {common_status_condition})"
#         )

#     # =====================================================
#     # SOIL INTAKER L3
#     # ONLY ASSIGNED SAMPLES
#     # =====================================================
#     if "Soil Intaker L3" in roles:
#         return (
#             f"(`tabSoil Sample Collection`.`_assign` LIKE '%%\"{user}\"%%' "
#             f"OR {common_status_condition})"
#         )

#     # DISTRICT OFFICE
#     if employee.employment_type == "District Office":
#         conditions.append("(client_type = 'Department')")

#     # BASIC PERMISSIONS
#     conditions.append(
#         f"`tabSoil Sample Collection`.owner = '{user}'"
#     )

#     conditions.append(
#         f"(`tabSoil Sample Collection`.`_assign` LIKE '%%\"{user}\"%%')"
#     )

#     # =====================================================
#     # COMMON FINAL STATUSES - ALL OTHER ROLES
#     # =====================================================
#     conditions.append(
#         f"({common_status_condition})"
#     )

#     # PSC OFFICER
#     if "slis_admin" in roles or "PSC Officer" in roles:
#         conditions.append(
#             "("
#             "employee_type = 'Lab' "
#             "OR (client_type = 'Department' "
#             "AND status IN ('With PSC Officer', 'Returned to PSC Officer (Overload)'))"
#             ")"
#         )

#     # ASSISTANT DIRECTOR
#     if "Soil Intaker L2" in roles and employee.custom_district_office_name:
#         conditions.append(
#             f"(employee_type = 'District Office' "
#             f"AND district_office_name = '{employee.custom_district_office_name}')"
#         )

#     # SENIOR CHEMIST
#     if "Soil Intaker L2" in roles and employee.custom_lab_name:
#         conditions.append(
#             f"(client_type = 'Department' "
#             f"AND target_lab = '{employee.custom_lab_name}' "
#             f"AND status IN ("
#             f"'With Senior Chemist', "
#             f"'With Research Assistant', "
#             f"'Transferred', "
#             f"'Returned', "
#             f"'completed', "
#             f"'SC Verifying Results', "
#             f"'Test Completed', "
#             f"'Under Lab Verification', "
#             f"'cancelled',"
#             f"'rejected',"
#             f"'sc verified results', "
#             f"'Ready to Publish', "
#             f"'Result Published'"
#             f"))"
#         )

#     # =====================================================
#     # SOIL INTAKER L2 - AD VERIFICATION
#     # All Soil Intaker L2 users can see Department samples
#     # at AD verification stage
#     # =====================================================
#     if "Soil Intaker L2" in roles:
#         conditions.append(
#             "(client_type = 'Department' "
#             "AND status IN ("
#             "'AD Verifying Results', "
#             "'AD Verified Results'"
#             "))"
#         )

#     # =====================================================
#     # NEW: SC VERIFICATION STAGE (Department) - EXPLICIT
#     # Soil Intaker L2 whose own lab matches target_lab should
#     # see samples currently at SC Verifying Results / Under
#     # Lab Verification.
#     # =====================================================
#     if "Soil Intaker L2" in roles and employee.custom_lab_name:
#         conditions.append(
#             f"(client_type = 'Department' "
#             f"AND target_lab = '{employee.custom_lab_name}' "
#             f"AND status IN ('SC Verifying Results', 'Under Lab Verification', "
#             f"'rejected', 'Test Completed', 'ready to publish', "
#             f"'Result Published', 'SC Verified Results', "
#             f"'AD Verified Results', 'AD Verifying Results'))"
#         )

#     # =====================================================
#     # NEW: RESULT-VERIFICATION STAGE ROUTES BACK TO THE
#     # ORIGINATING DISTRICT OFFICE (Department only).
#     # Once status reaches one of these, the sample belongs
#     # with the Assistant Director (Soil Intaker L2) of the
#     # district office it originally came from.
#     # =====================================================
#     if "Soil Intaker L2" in roles and employee.custom_district_office_name:
#         conditions.append(
#             f"(client_type = 'Department' "
#             f"AND employee_type = 'District Office' "
#             f"AND district_office_name = '{employee.custom_district_office_name}' "
#             f"AND status IN ("
#             f"'SC Verified Results', "
#             f"'AD Verified Results', "
#             f"'AD Verifying Results'"
#             f"))"
#         )

#     # =====================================================
#     # NOTE: Farmer/Consultancy final stages
#     # =====================================================

#     # FARMER / CONSULTANCY
#     if employee.custom_lab_name and employee.employment_type != "District Office":
#         conditions.append(
#             f"(client_type IN ('Farmer', 'Consultancy') "
#             f"AND lab_name = '{employee.custom_lab_name}')"
#         )

#     if conditions:
#         return f"({' OR '.join(set(conditions))})"

#     return ""


# def employee_permission_query(user=None):
#     user = user or frappe.session.user
#     roles = frappe.get_roles(user)

#     # ADMIN / MD - Full access
#     if user == "Administrator" or "slis_admin" in roles:
#         return ""

#     # Soil Intaker L2 - Senior Chemist (lab) and Assistant Director (district office)
#     if "Soil Intaker L2" in roles:
#         employee = frappe.db.get_value(
#             "Employee",
#             {"user_id": user},
#             ["custom_lab_name", "custom_district_office_name"],
#             as_dict=True,
#         )

#         if not employee:
#             return "1=0"

#         conditions = [f"`tabEmployee`.`user_id` = {frappe.db.escape(user)}"]

#         if employee.custom_lab_name:
#             conditions.append(
#                 f"`tabEmployee`.`custom_lab_name` = {frappe.db.escape(employee.custom_lab_name)}"
#             )

#         if employee.custom_district_office_name:
#             conditions.append(
#                 f"`tabEmployee`.`custom_district_office_name` = {frappe.db.escape(employee.custom_district_office_name)}"
#             )

#         return "(" + " OR ".join(conditions) + ")"

#     # Other roles are not restricted by this query
#     return ""



# @frappe.whitelist()
# def can_import_template():
#     """True only for Soil Intaker L1 users whose Employee.employment_type is 'Lab'."""
#     user = frappe.session.user
#     if user == "Administrator":
#         return True  # remove this line if even Administrator should not see the button
#     return bool(_is_lab_intaker(user))










# nnew code with the RA being able to see the soil samples that they created adn they are ebing assigned

import frappe

# Roles that, if the user also has them, remove the "own records only" restriction
INTAKER_EXEMPT_ROLES = {"System Manager"}


def _is_lab_intaker(user):
    """True if user has Soil Intaker L1 AND Employee.employment_type == 'Lab'."""
    if user == "Administrator":
        return False

    roles = set(frappe.get_roles(user))
    if "Soil Intaker L1" not in roles or roles & INTAKER_EXEMPT_ROLES:
        return False

    employment_type = frappe.db.get_value(
        "Employee", {"user_id": user}, "employment_type"
    )
    return employment_type == "Lab"


def get_intaker_condition(user=None):
    """Returns an SQL condition string for restricted users, else None.

    Restricted users see records they created OR are assigned to.
    """
    user = user or frappe.session.user
    if not _is_lab_intaker(user):
        return None

    # _assign holds a JSON list like ["a@b.com", "c@d.com"]
    # frappe.db.escape() handles the % escaping itself
    pattern = '%"{0}"%'.format(user)

    # Outer brackets matter: the OR must not leak into other list filters
    return (
        "(`tabSoil Sample Collection`.`owner` = {0} "
        "OR `tabSoil Sample Collection`.`_assign` LIKE {1})"
    ).format(frappe.db.escape(user), frappe.db.escape(pattern))


def has_sample_permission(doc, user=None, permission_type=None):
    """Blocks opening, by URL, a record the user neither created nor is assigned to."""
    user = user or frappe.session.user
    if not _is_lab_intaker(user):
        return True

    # Allow creating new records
    if permission_type == "create" or doc.is_new():
        return True

    # Allow the creator
    if doc.owner == user:
        return True

    assigned = frappe.parse_json(doc.get("_assign") or "[]")
    return user in assigned


def sample_permission_query(user=None):
    user = user or frappe.session.user
    roles = frappe.get_roles(user)

    # ADMIN / MD - Full access
    if user == "Administrator" or "slis_admin" in roles:
        return ""

    # =====================================================
    # NEW: Lab employees with Soil Intaker L1 see ONLY the
    # records created by them or assigned to them
    # =====================================================
    intaker_condition = get_intaker_condition(user)
    if intaker_condition:
        return intaker_condition

    # Employee details fetch cheyyunnu
    employee = frappe.db.get_value(
        "Employee",
        {"user_id": user},
        ["employment_type", "custom_lab_name", "custom_district_office_name"],
        as_dict=True
    )

    if not employee:
        return f"`tabSoil Sample Collection`.owner = '{user}'"

    conditions = []

    # =====================================================
    # COMMON FINAL STATUSES - ALL ROLES
    # =====================================================
    common_status_condition = (
        "status IN ("
        "'Test Completed', "
        "'Ready to Publish', "
        "'Result Published', "
        "'SC Verified Results'"
        ")"
    )

    # =====================================================
    # SOIL INTAKER L1 / SOIL TESTER L1
    # ONLY OWN CREATED + ASSIGNED SAMPLES, PLUS (for Soil
    # Intaker L1 only) Farmer/Consultancy samples that have
    # reached the final stages, lab-wise.
    # =====================================================
    if "Soil Intaker L1" in roles or "Soil Tester L1" in roles:

        base_condition = (
            f"`tabSoil Sample Collection`.owner = '{user}' "
            f"OR `tabSoil Sample Collection`.`_assign` LIKE '%%\"{user}\"%%'"
        )

        extra_condition = ""
        if "Soil Intaker L1" in roles and employee.custom_lab_name:
            extra_condition = (
                f" OR (client_type IN ('Farmer', 'Consultancy') "
                f"AND employee_type = 'Lab' "
                f"AND lab_name = '{employee.custom_lab_name}' "
                f"AND status IN ("
                f"'Test Completed', "
                f"'Ready to Publish', "
                f"'Result Published', "
                f"'SC Verified Results'"
                f"))"
            )

        return (
            f"({base_condition}"
            f"{extra_condition}"
            f" OR {common_status_condition})"
        )

    # =====================================================
    # SOIL INTAKER L3
    # ONLY ASSIGNED SAMPLES
    # =====================================================
    if "Soil Intaker L3" in roles:
        return (
            f"(`tabSoil Sample Collection`.`_assign` LIKE '%%\"{user}\"%%' "
            f"OR {common_status_condition})"
        )

    # DISTRICT OFFICE
    if employee.employment_type == "District Office":
        conditions.append("(client_type = 'Department')")

    # BASIC PERMISSIONS
    conditions.append(
        f"`tabSoil Sample Collection`.owner = '{user}'"
    )

    conditions.append(
        f"(`tabSoil Sample Collection`.`_assign` LIKE '%%\"{user}\"%%')"
    )

    # =====================================================
    # COMMON FINAL STATUSES - ALL OTHER ROLES
    # =====================================================
    conditions.append(
        f"({common_status_condition})"
    )

    # PSC OFFICER
    if "slis_admin" in roles or "PSC Officer" in roles:
        conditions.append(
            "("
            "employee_type = 'Lab' "
            "OR (client_type = 'Department' "
            "AND status IN ('With PSC Officer', 'Returned to PSC Officer (Overload)'))"
            ")"
        )

    # ASSISTANT DIRECTOR
    if "Soil Intaker L2" in roles and employee.custom_district_office_name:
        conditions.append(
            f"(employee_type = 'District Office' "
            f"AND district_office_name = '{employee.custom_district_office_name}')"
        )

    # SENIOR CHEMIST
    if "Soil Intaker L2" in roles and employee.custom_lab_name:
        conditions.append(
            f"(client_type = 'Department' "
            f"AND target_lab = '{employee.custom_lab_name}' "
            f"AND status IN ("
            f"'With Senior Chemist', "
            f"'With Research Assistant', "
            f"'Transferred', "
            f"'Returned', "
            f"'completed', "
            f"'SC Verifying Results', "
            f"'Test Completed', "
            f"'Under Lab Verification', "
            f"'cancelled',"
            f"'rejected',"
            f"'sc verified results', "
            f"'Ready to Publish', "
            f"'Result Published'"
            f"))"
        )

    # =====================================================
    # SOIL INTAKER L2 - AD VERIFICATION
    # All Soil Intaker L2 users can see Department samples
    # at AD verification stage
    # =====================================================
    if "Soil Intaker L2" in roles:
        conditions.append(
            "(client_type = 'Department' "
            "AND status IN ("
            "'AD Verifying Results', "
            "'AD Verified Results'"
            "))"
        )

    # =====================================================
    # NEW: SC VERIFICATION STAGE (Department) - EXPLICIT
    # Soil Intaker L2 whose own lab matches target_lab should
    # see samples currently at SC Verifying Results / Under
    # Lab Verification.
    # =====================================================
    if "Soil Intaker L2" in roles and employee.custom_lab_name:
        conditions.append(
            f"(client_type = 'Department' "
            f"AND target_lab = '{employee.custom_lab_name}' "
            f"AND status IN ('SC Verifying Results', 'Under Lab Verification', "
            f"'rejected', 'Test Completed', 'ready to publish', "
            f"'Result Published', 'SC Verified Results', "
            f"'AD Verified Results', 'AD Verifying Results'))"
        )

    # =====================================================
    # NEW: RESULT-VERIFICATION STAGE ROUTES BACK TO THE
    # ORIGINATING DISTRICT OFFICE (Department only).
    # Once status reaches one of these, the sample belongs
    # with the Assistant Director (Soil Intaker L2) of the
    # district office it originally came from.
    # =====================================================
    if "Soil Intaker L2" in roles and employee.custom_district_office_name:
        conditions.append(
            f"(client_type = 'Department' "
            f"AND employee_type = 'District Office' "
            f"AND district_office_name = '{employee.custom_district_office_name}' "
            f"AND status IN ("
            f"'SC Verified Results', "
            f"'AD Verified Results', "
            f"'AD Verifying Results'"
            f"))"
        )

    # =====================================================
    # NOTE: Farmer/Consultancy final stages
    # =====================================================

    # FARMER / CONSULTANCY
    if employee.custom_lab_name and employee.employment_type != "District Office":
        conditions.append(
            f"(client_type IN ('Farmer', 'Consultancy') "
            f"AND lab_name = '{employee.custom_lab_name}')"
        )

    if conditions:
        return f"({' OR '.join(set(conditions))})"

    return ""


def employee_permission_query(user=None):
    user = user or frappe.session.user
    roles = frappe.get_roles(user)

    # ADMIN / MD - Full access
    if user == "Administrator" or "slis_admin" in roles:
        return ""

    # Soil Intaker L2 - Senior Chemist (lab) and Assistant Director (district office)
    if "Soil Intaker L2" in roles:
        employee = frappe.db.get_value(
            "Employee",
            {"user_id": user},
            ["custom_lab_name", "custom_district_office_name"],
            as_dict=True,
        )

        if not employee:
            return "1=0"

        conditions = [f"`tabEmployee`.`user_id` = {frappe.db.escape(user)}"]

        if employee.custom_lab_name:
            conditions.append(
                f"`tabEmployee`.`custom_lab_name` = {frappe.db.escape(employee.custom_lab_name)}"
            )

        if employee.custom_district_office_name:
            conditions.append(
                f"`tabEmployee`.`custom_district_office_name` = {frappe.db.escape(employee.custom_district_office_name)}"
            )

        return "(" + " OR ".join(conditions) + ")"

    # Other roles are not restricted by this query
    return ""



@frappe.whitelist()
def can_import_template():
    """True only for Soil Intaker L1 users whose Employee.employment_type is 'Lab'."""
    user = frappe.session.user
    if user == "Administrator":
        return True  # remove this line if even Administrator should not see the button
    return bool(_is_lab_intaker(user))