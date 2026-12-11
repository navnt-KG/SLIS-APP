# Controller for the "Monthly Target" doctype
# Location: apps/slis_app/slis_app/<module>/doctype/monthly_target/monthly_target.py
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, getdate

from slis_app.api.target_utils import (
    FY_FIELD, LAB_FIELD, LAB_TARGET, MONTHLY_TARGET, OTHER_FIELD, PER_RA_FIELD,
    PROFILE_FIELD, RA_COUNT_FIELD, RA_SETTINGS, TARGET_FIELD, get_lab_table_fieldname,
)


class MonthlyTarget(Document):
    def validate(self):
        self.check_schema()
        self.validate_unique_year()
        self.calculate_targets()
        self.warn_ra_count_mismatch()

    def on_update(self):
        self.sync_ra_settings()

    # ------------------------------------------------------------------
    def check_schema(self):
        """Fail loudly (instead of silently calculating 0) if a fieldname differs."""
        parent_missing = [f for f in (FY_FIELD, PROFILE_FIELD, OTHER_FIELD, PER_RA_FIELD)
                          if not self.meta.has_field(f)]
        child_meta = frappe.get_meta(LAB_TARGET)
        child_missing = [f for f in (LAB_FIELD, RA_COUNT_FIELD, TARGET_FIELD)
                         if not child_meta.has_field(f)]
        if parent_missing or child_missing or not get_lab_table_fieldname():
            frappe.throw(
                _("Field names in Monthly Target do not match target_utils.py. "
                  "Missing on Monthly Target: {0}. Missing on Lab Target: {1}. "
                  "Edit the constants at the top of slis_app/api/target_utils.py.").format(
                    ", ".join(parent_missing) or "-", ", ".join(child_missing) or "-")
            )

    def validate_unique_year(self):
        if frappe.db.exists(MONTHLY_TARGET, {FY_FIELD: self.get(FY_FIELD), "name": ["!=", self.name or ""]}):
            frappe.throw(
                _("A Monthly Target already exists for {0}. Edit that one instead of creating another.")
                .format(self.get(FY_FIELD))
            )

    def calculate_targets(self):
        """per-RA target = profile + other;  lab target = per-RA target x number of RAs."""
        per_ra = cint(self.get(PROFILE_FIELD)) + cint(self.get(OTHER_FIELD))
        self.set(PER_RA_FIELD, per_ra)

        seen = set()
        for row in self.get(get_lab_table_fieldname()) or []:
            lab = row.get(LAB_FIELD)
            if not lab:
                frappe.throw(_("Row {0}: Lab Name is required.").format(row.idx))
            if lab in seen:
                frappe.throw(_("Row {0}: {1} is listed more than once.").format(row.idx, lab))
            seen.add(lab)

            ra_count = cint(row.get(RA_COUNT_FIELD))
            if ra_count < 0:
                frappe.throw(_("Row {0}: RA Count cannot be negative.").format(row.idx))
            row.set(RA_COUNT_FIELD, ra_count)
            row.set(TARGET_FIELD, per_ra * ra_count)

    # ------------------------------------------------------------------
    def _fy_dates(self):
        return frappe.db.get_value(
            "Fiscal Year", self.get(FY_FIELD), ["year_start_date", "year_end_date"], as_dict=True
        )

    def warn_ra_count_mismatch(self):
        """Non-blocking hint: entered RA count vs active RA Target Settings of that lab."""
        fy = self._fy_dates()
        rows = self.get(get_lab_table_fieldname()) or []
        labs = [r.get(LAB_FIELD) for r in rows if r.get(LAB_FIELD)]
        if not fy or not labs:
            return

        counts = dict(frappe.db.sql(
            f"""
            SELECT laboratory, COUNT(*) FROM `tab{RA_SETTINGS}`
            WHERE active = 1 AND laboratory IN %s
              AND (effective_from IS NULL OR effective_from <= %s)
              AND (effective_to IS NULL OR effective_to >= %s)
            GROUP BY laboratory
            """,
            (tuple(labs), fy.year_end_date, fy.year_start_date),
        ))
        msgs = []
        for r in rows:
            active = counts.get(r.get(LAB_FIELD), 0)
            if active != cint(r.get(RA_COUNT_FIELD)):
                msgs.append(
                    _("{0}: RA Count is {1} but {2} active Research Assistant Target Settings exist.")
                    .format(r.get(LAB_FIELD), cint(r.get(RA_COUNT_FIELD)), active)
                )
        if msgs:
            frappe.msgprint("<br>".join(msgs), title=_("Please check RA counts"), indicator="orange")

    def sync_ra_settings(self):
        """Push the per-RA targets into every RA Target Settings of these labs for this FY."""
        fy = self._fy_dates()
        rows = self.get(get_lab_table_fieldname()) or []
        labs = [r.get(LAB_FIELD) for r in rows if r.get(LAB_FIELD)]
        if not fy or not labs:
            return

        profile, other = cint(self.get(PROFILE_FIELD)), cint(self.get(OTHER_FIELD))
        settings = frappe.get_all(
            RA_SETTINGS,
            filters={"laboratory": ["in", labs]},
            fields=["name", "effective_from", "effective_to",
                    "monthly_fertility_target", "monthly_profile_target"],
        )

        updated = 0
        for s in settings:
            if s.effective_from and getdate(s.effective_from) > getdate(fy.year_end_date):
                continue
            if s.effective_to and getdate(s.effective_to) < getdate(fy.year_start_date):
                continue
            if cint(s.monthly_fertility_target) == other and cint(s.monthly_profile_target) == profile:
                continue
            frappe.db.set_value(
                RA_SETTINGS, s.name,
                {"monthly_fertility_target": other, "monthly_profile_target": profile},
            )
            updated += 1

        if updated:
            frappe.msgprint(
                _("Targets updated on {0} Research Assistant Target Settings record(s).").format(updated),
                indicator="green", alert=True,
            )