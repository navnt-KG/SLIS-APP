frappe.query_reports["Soil Sample Life Cycle Report"] = {
    filters: [
        {
            fieldname: "collection_id",
            label: __("Soil Sample Collection"),
            fieldtype: "Link",
            options: "Soil Sample Collection",
        },
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date",
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date",
        },
        {
            fieldname: "performed_by",
            label: __("Performed By"),
            fieldtype: "Link",
            options: "User",
        },
    ],
};