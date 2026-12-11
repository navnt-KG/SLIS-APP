
import frappe
from frappe import _
from frappe.utils import cint


@frappe.whitelist()
def search(text, start=0, limit=20, doctype=""):
    """
    SLIS global search.

    Identifier searches containing '/' require the complete identifier
    to occur in indexed content. Ordinary keyword searches retain
    standard Frappe full-text matching.
    """
    from frappe.desk.doctype.global_search_settings.global_search_settings import (
        get_doctypes_for_global_search,
    )
    from frappe.query_builder.functions import Match

    text = (text or "").strip()
    start = max(cint(start), 0)
    limit = max(cint(limit), 1)

    if not text:
        return []

    # Respect both Global Search Settings and user read permissions.
    configured_doctypes = get_doctypes_for_global_search()
    readable_doctypes = set(frappe.get_user().get_can_read())

    allowed_doctypes = [
        dt for dt in configured_doctypes
        if dt in readable_doctypes
    ]

    if doctype:
        if doctype not in allowed_doctypes:
            return []
        allowed_doctypes = [doctype]

    if not allowed_doctypes:
        return []

    # Identifier search: match the complete identifier, not token fragments.
    if "/" in text:
        placeholders = ", ".join(["%s"] * len(allowed_doctypes))

        sql = f"""
            SELECT doctype, name, content, 1.0 AS rank
            FROM `__global_search`
            WHERE LOCATE(%s, content) > 0
              AND doctype IN ({placeholders})
            ORDER BY FIELD(doctype, {placeholders}), name
            LIMIT %s OFFSET %s
        """

        params = [
            text,
            *allowed_doctypes,
            *allowed_doctypes,
            limit,
            start,
        ]

        return frappe.db.sql(sql, params, as_dict=True)

    # Ordinary keyword search: retain Frappe's full-text matching.
    results = []

    for word in dict.fromkeys(text.split("&")):
        word = word.strip()
        if not word:
            continue

        global_search = frappe.qb.Table("__global_search")
        rank = Match(global_search.content).Against(word)

        query = (
            frappe.qb.from_(global_search)
            .select(
                global_search.doctype,
                global_search.name,
                global_search.content,
                rank.as_("rank"),
            )
            .where(rank)
            .where(global_search.doctype.isin(allowed_doctypes))
            .orderby("rank", order=frappe.qb.desc)
            .limit(limit)
        )

        if start:
            query = query.offset(start)

        results.extend(query.run(as_dict=True))

    # Preserve the configured DocType priority.
    priority = {
        dt: index for index, dt in enumerate(allowed_doctypes)
    }

    results = [
        result for result in results
        if result.rank > 0
    ]

    results.sort(
        key=lambda result: (
            priority.get(result.doctype, 9999),
            -float(result.rank),
        )
    )

    final_results = []
    seen = set()

    for result in results:
        key = (result.doctype, result.name)

        if key in seen:
            continue

        seen.add(key)

        try:
            meta = frappe.get_meta(result.doctype)
            if meta.image_field:
                result.image = frappe.db.get_value(
                    result.doctype,
                    result.name,
                    meta.image_field,
                )
        except Exception:
            pass

        final_results.append(result)

    return final_results[:limit]
