import frappe
from frappe import _

DOCTYPE = "Soil Sample Collection"


def _get_children(sample_name, sample):
    """Child samples of a master / master profile sample (what its HTML table shows)."""

    # MASTER SAMPLE: children are the generated variants
    if sample.is_master_sample:
        return frappe.get_all(
            DOCTYPE,
            filters={"parent_sample": sample_name},
            order_by="creation asc, name asc",
            pluck="name",
        )

    # MASTER PROFILE SAMPLE: children are its layer samples, e.g. "<ref> (1/3)"
    # NOTE: same lookup used for the transfer sync; adjust if your layers are linked differently
    if sample.master_profile_sample and sample.parent_sample:
        base_ref = sample.reference_sample_id or sample_name
        return frappe.get_all(
            DOCTYPE,
            filters={
                "parent_sample": sample.parent_sample,
                "reference_sample_id": ["like", f"{base_ref} (%/%)"],
                "name": ["!=", sample_name],
            },
            order_by="name asc",
            pluck="name",
        )

    return None  # a normal sample: use it as it is


def _expand_selection(names):
    """Replace master / profile samples by their children and remove duplicates."""
    final, seen = [], set()

    for sample_name in names:
        sample = frappe.db.get_value(
            DOCTYPE,
            sample_name,
            ["is_master_sample", "master_profile_sample", "parent_sample", "reference_sample_id"],
            as_dict=True,
        )
        if not sample:
            continue

        children = _get_children(sample_name, sample)

        if children is None:
            candidates = [sample_name]
        elif children:
            candidates = children
        else:
            frappe.throw(_("{0} has no child samples to include in the cover letter.").format(sample_name))

        for candidate in candidates:
            if candidate not in seen:
                seen.add(candidate)
                final.append(candidate)

    return final


@frappe.whitelist()
def download_transfer_letter(name, selected_names=None, format="Transfer Cover Letterr"):
    """
    Render the transfer cover letter print format as a PDF.

    name            -> first selected record (fallback if nothing else is passed)
    selected_names  -> JSON list of all selected records
    format          -> print format name
    """
    selected = frappe.parse_json(selected_names) if selected_names else [name]
    if not selected:
        frappe.throw(_("No sample records were selected."))

    for sample_name in selected:
        frappe.has_permission(DOCTYPE, "read", sample_name, throw=True)

    names = _expand_selection(selected)
    if not names:
        frappe.throw(_("No samples found for the selected records."))

    # All final samples must belong to the same parent (uniform test parameters)
    parents = {frappe.db.get_value(DOCTYPE, n, "parent_sample") for n in names}
    if len(parents) > 1:
        frappe.throw(_("All selected records must have the same Parent Sample."))

    # Print format reads this; passed as a real list (Jinja cannot call parse_json)
    frappe.form_dict["selected_names"] = list(names)

    pdf = frappe.get_print(DOCTYPE, names[0], print_format=format, as_pdf=True)

    safe_name = str(names[0]).replace("/", "-")
    frappe.local.response.filename = f"Transfer-Cover-Letter-{safe_name}.pdf"
    frappe.local.response.filecontent = pdf
    frappe.local.response.type = "pdf"