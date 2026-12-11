# Controller for the "Research Assistant Target Settings" doctype
# Location: apps/slis_app/slis_app/<module>/doctype/research_assistant_target_settings/
#           research_assistant_target_settings.py
from datetime import date

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, getdate

from slis_app.api.target_utils import RA_SETTINGS, get_per_ra_targets


class ResearchAssistantTargetSettings(Document):
    def validate(self):
        self.fill_user_id()
        self.validate_dates()
        self.default_targets()
        self.validate_overlap()

    def fill_user_id(self):
        """Assignments (ToDo) are recorded against the User, so the RA must have one."""
        if self.employee and not self.user_id:
            self.user_id = frappe.db.get_value("Employee", self.employee, "user_id")
        if self.active and not self.user_id:
            frappe.throw(
                _("Employee {0} has no User ID. Set the User on the Employee record, "
                  "otherwise samples assigned to this RA cannot be counted.").format(self.employee)
            )

    def validate_dates(self):
        if self.effective_from and self.effective_to and getdate(self.effective_to) < getdate(self.effective_from):
            frappe.throw(_("Effective To cannot be before Effective From."))

    def default_targets(self):
        """If targets were left blank, take them from the Monthly Target of that financial year."""
        if self.effective_from and not cint(self.monthly_fertility_target) and not cint(self.monthly_profile_target):
            profile, other = get_per_ra_targets(self.effective_from)
            self.monthly_profile_target = profile
            self.monthly_fertility_target = other

    def validate_overlap(self):
        if not self.active or not self.employee:
            return
        start = getdate(self.effective_from) if self.effective_from else date.min
        end = getdate(self.effective_to) if self.effective_to else date.max

        others = frappe.get_all(
            RA_SETTINGS,
            filters={"employee": self.employee, "active": 1, "name": ["!=", self.name or ""]},
            fields=["name", "effective_from", "effective_to"],
        )
        for o in others:
            o_start = getdate(o.effective_from) if o.effective_from else date.min
            o_end = getdate(o.effective_to) if o.effective_to else date.max
            if o_start <= end and o_end >= start:
                frappe.throw(
                    _("{0} already has an active record ({1}) covering these dates.")
                    .format(self.employee, o.name)
                )