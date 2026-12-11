import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.naming import make_autoname


class CampaignManager(Document):
    def autoname(self):
        if not self.district or not self.panchayath or not self.campaign_year:
            frappe.throw(
                _("District, Panchayath and Campaign Year are required.")
            )

        year = str(self.campaign_year)

        if not year.isdigit() or len(year) != 4:
            frappe.throw(_("Campaign Year must be a four-digit year."))

        prefix = (
            f"STC/{self.district}/"
            f"{self.panchayath}/{year}/"
        )

        self.name = make_autoname(prefix + ".#####")

    def validate(self):
        if (
            self.start_date
            and self.end_date
            and self.end_date < self.start_date
        ):
            frappe.throw(_("End Date cannot be before Start Date."))

        if self.district and self.panchayath:
            panchayath_district = frappe.db.get_value(
                "Panchayath",
                self.panchayath,
                "district",
            )

            if panchayath_district != self.district:
                frappe.throw(
                    _("The selected Panchayath does not belong to the selected District.")
                )