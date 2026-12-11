
import io
import os
import re
import zipfile

import frappe
from frappe import _
from frappe.utils import cstr


def safe_filename(filename):
    """Prevent attachment names from creating ZIP subdirectories."""
    filename = os.path.basename(filename or "attachment")
    filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", filename)
    return filename or "attachment"


def unique_filename(filename, used_names):
    """Avoid overwriting files with duplicate names inside the ZIP."""
    filename = safe_filename(filename)
    stem, extension = os.path.splitext(filename)
    candidate = filename
    counter = 1

    while candidate.casefold() in used_names:
        candidate = f"{stem}_{counter}{extension}"
        counter += 1

    used_names.add(candidate.casefold())
    return candidate


@frappe.whitelist()
def print_download_all(doctype, name, print_format=None):
    # 1. Validate access to the document.
    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")

    # 2. Validate the requested Print Format.
    if print_format:
        pf = frappe.get_doc("Print Format", print_format)
        if pf.doc_type != doctype:
            frappe.throw(_("This Print Format belongs to another DocType."))

        pf.check_permission("read")

    # 3. Generate the PDF using Frappe's print engine.
    pdf_data = frappe.get_print(
        doctype,
        name,
        print_format=print_format,
        as_pdf=True,
    )

    if not pdf_data:
        frappe.throw(_("Could not generate the PDF."))

    # 4. Retrieve attachments directly linked to this document.
    attachments = frappe.get_list(
        "File",
        filters={
            "attached_to_doctype": doctype,
            "attached_to_name": name,
            "is_folder": 0,
        },
        fields=["name", "file_name"],
        page_length=0,
    )

    # 5. Build the ZIP in memory; no permanent ZIP file is stored.
    buffer = io.BytesIO()
    used_names = set()

    with zipfile.ZipFile(
        buffer, mode="w", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        pdf_name = unique_filename(
            f"{name}.pdf", used_names
        )
        archive.writestr(pdf_name, pdf_data)

        for attachment in attachments:
            file_doc = frappe.get_doc("File", attachment.name)

            if file_doc.is_folder or not file_doc.file_url:
                continue

            # Read via Frappe so private-file path validation is applied.
            content = file_doc.get_content()

            attachment_name = unique_filename(
                attachment.file_name or file_doc.file_name,
                used_names,
            )

            archive.writestr(
                f"Attachments/{attachment_name}",
                content,
            )

    # 6. Return the ZIP as a browser download.
    buffer.seek(0)

    frappe.local.response.filename = (
        f"{safe_filename(name)}_documents.zip"
    )
    frappe.local.response.filecontent = buffer.getvalue()
    frappe.local.response.type = "download"
