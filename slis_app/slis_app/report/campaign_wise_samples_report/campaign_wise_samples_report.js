// // Copyright (c) 2026, navaneeth and contributors
// // For license information, please see license.txt

// const REPORT_NAME =
//     "Campaign Wise Samples Report";

// frappe.query_reports[REPORT_NAME] = {
//     filters: [
//         {
//             fieldname: "district",
//             label: __("District"),
//             fieldtype: "Link",
//             options: "District",
//             reqd: 0,
//         },
//         {
//             fieldname: "from_date",
//             label: __("From Date"),
//             fieldtype: "Date",
//             default: frappe.datetime.add_months(
//                 frappe.datetime.get_today(),
//                 -11
//             ),
//             reqd: 0,
//         },
//         {
//             fieldname: "to_date",
//             label: __("To Date"),
//             fieldtype: "Date",
//             default: frappe.datetime.get_today(),
//             reqd: 0,
//         },
//     ],

//     onload: function (report) {
//         report.page.add_inner_button(__("Print Report"), function () {
//             frappe.query_report.print_report();
//         });
//     },
// };














// Copyright (c) 2026, navaneeth and contributors
// For license information, please see license.txt

const REPORT_NAME = "Campaign Wise Samples Report";

// Same logos as the Soil Sample Client Summary report
const LOGO_LEFT = "/files/Slis_logo.png";
const LOGO_RIGHT = "/files/kerala_govt_logo.png";

frappe.query_reports[REPORT_NAME] = {
    filters: [
        {
            fieldname: "district",
            label: __("District"),
            fieldtype: "Link",
            options: "District",
            reqd: 0,
        },
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date",
            default: frappe.datetime.add_months(frappe.datetime.get_today(), -11),
            reqd: 0,
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 0,
        },
    ],

    onload: function (report) {
        report.page.add_inner_button(__("Print Report"), function () {
            print_filtered_report(report);
        });
    },
};

function abs_url(url) {
    if (!url) return "";
    return /^https?:\/\//i.test(url) ? url : window.location.origin + url;
}

function print_filtered_report(report) {
    const dt = report.datatable;
    if (!dt) {
        frappe.msgprint(__("Please run the report first."));
        return;
    }

    // Organisation name from the logged-in user's Employee record
    frappe.call({
        method: "frappe.client.get_value",
        args: {
            doctype: "Employee",
            filters: { user_id: frappe.session.user },
            fieldname: ["custom_lab_name", "custom_district_office_name"],
        },
        callback: function (r) {
            let org_name = "Soil Laboratory Information System";
            if (r && r.message) {
                org_name =
                    r.message.custom_lab_name ||
                    r.message.custom_district_office_name ||
                    org_name;
            }
            build_and_print(report, dt, org_name);
        },
        error: function () {
            build_and_print(report, dt, "Soil Laboratory Information System");
        },
    });
}

function build_and_print(report, dt, org_name) {
    const dm = dt.datamanager;
    const esc = frappe.utils.escape_html;

    // Visible data columns (skip Sr No / checkbox helper columns)
    const col_idx = [];
    dm.columns.forEach((c, i) => {
        if (c.id && !String(c.id).startsWith("_") && !c.hidden) col_idx.push(i);
    });

    // ---- Read what is typed in the inline filter row (under the column headers) ----
    const active_filters = {};
    $(dt.wrapper)
        .find(".dt-filter")
        .each(function () {
            const v = ($(this).val() || "").toString().trim();
            const idx = $(this).attr("data-col-index");
            if (v !== "" && idx !== undefined) active_filters[idx] = v.toLowerCase();
        });

    function cell_matches(content, term) {
        const text = String(content === null || content === undefined ? "" : content)
            .toLowerCase()
            .trim();

        // Numeric operators, e.g. >5, <=3, =0
        const m = term.match(/^(>=|<=|>|<|=)\s*(-?\d+(\.\d+)?)$/);
        if (m) {
            const n = parseFloat(text);
            const t = parseFloat(m[2]);
            if (isNaN(n)) return false;
            switch (m[1]) {
                case ">": return n > t;
                case "<": return n < t;
                case ">=": return n >= t;
                case "<=": return n <= t;
                case "=": return n === t;
            }
        }
        return text.includes(term);
    }

    // Keep the grid's current sort order, then apply the inline filters
    const view_rows = dm.rowViewOrder
        .map((r) => dm.rows[r])
        .filter(Boolean)
        .filter((row) =>
            Object.keys(active_filters).every((idx) =>
                cell_matches(row[idx] ? row[idx].content : "", active_filters[idx])
            )
        );

    const totals = {};
    const int_cols = [
        "samples_received",
        "samples_tested",
        "results_published",
        "pending_samples",
    ];

    const head = col_idx.map((i) => `<th>${esc(dm.columns[i].name)}</th>`).join("");

    const body = view_rows
        .map((row, n) => {
            const tds = col_idx
                .map((i) => {
                    const col = dm.columns[i];
                    let val = row[i] ? row[i].content : "";
                    if (val === null || val === undefined) val = "";
                    if (int_cols.includes(col.id)) {
                        const num = parseInt(val) || 0;
                        totals[col.id] = (totals[col.id] || 0) + num;
                        return `<td class="num">${num}</td>`;
                    }
                    return `<td>${esc(String(val))}</td>`;
                })
                .join("");
            return `<tr><td class="num">${n + 1}</td>${tds}</tr>`;
        })
        .join("");

    const total_row = `<tr class="total"><td></td>${col_idx
        .map((i, k) => {
            const id = dm.columns[i].id;
            if (k === 0) return `<td>Total</td>`;
            return int_cols.includes(id)
                ? `<td class="num">${totals[id] || 0}</td>`
                : `<td></td>`;
        })
        .join("")}</tr>`;

    // Applied top-level filters (District, From Date, To Date)
    const f = report.get_filter_values ? report.get_filter_values() : {};
    const applied = Object.keys(f)
        .filter((k) => f[k])
        .map((k) => `${esc(frappe.model.unscrub(k))}: ${esc(String(f[k]))}`)
        .join(" &nbsp;|&nbsp; ");

    // Applied inline (column) filters
    const col_names = dm.columns.map((c) => c.name);
    const inline_applied = Object.keys(active_filters)
        .map((idx) => `${esc(String(col_names[idx]))}: ${esc(active_filters[idx])}`)
        .join(" &nbsp;|&nbsp; ");

    const report_title = report.report_name || REPORT_NAME;
    const currentDate = new Date().toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
    });

    const html = `
    <html>
    <head>
        <meta charset="utf-8">
        <title>${esc(report_title)}</title>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Malayalam:wght@400;700&display=swap');

            @page { size: A4 landscape; margin: 12mm; }
            body { font-family: 'Noto Sans Malayalam', Arial, sans-serif; font-size: 12px; color: #000; padding: 10px; }

            .header-container { display: flex; align-items: center; justify-content: space-between; border-bottom: 2px solid #000; padding-bottom: 15px; margin-bottom: 15px; }
            .logo-left, .logo-right { width: 70px; height: auto; object-fit: contain; }
            .header-text { text-align: center; flex-grow: 1; margin: 0 15px; }
            .header-text h3 { margin: 0; font-size: 18px; font-weight: bold; }
            .header-text .ml-text { font-size: 14px; margin-top: 4px; font-weight: 500; }
            .header-text .report-title { font-size: 15px; margin-top: 6px; font-weight: bold; text-decoration: underline; }

            .date-section { text-align: right; font-size: 12px; margin-bottom: 6px; }
            .sub { text-align: center; margin-bottom: 10px; font-size: 11px; }

            table { width: 100%; border-collapse: collapse; margin-top: 6px; }
            th, td { border: 1px solid #000; padding: 4px 6px; }
            th { background: #eee; }
            .num { text-align: right; }
            .total td { font-weight: bold; background: #f5f5f5; }
        </style>
    </head>
    <body>
        <div class="header-container">
            <img src="${abs_url(LOGO_LEFT)}" class="logo-left" alt="SLIS Logo">
            <div class="header-text">
                <h3>${esc(org_name)}</h3>
                <div class="ml-text">മണ്ണ് പര്യവേക്ഷണ മണ്ണ് സംരക്ഷണ വകുപ്പ്<br>കേരള സർക്കാർ</div>
                <div class="report-title">${esc(report_title)}</div>
            </div>
            <img src="${abs_url(LOGO_RIGHT)}" class="logo-right" alt="Kerala Govt Logo">
        </div>

        <div class="date-section"><strong>Date:</strong> ${currentDate}</div>
        <div class="sub">${applied}${inline_applied ? "<br>Column filters: " + inline_applied : ""}</div>

        <table>
            <thead><tr><th>#</th>${head}</tr></thead>
            <tbody>${body}${total_row}</tbody>
        </table>
    </body>
    </html>`;

    const w = window.open("", "_blank");
    w.document.write(html);
    w.document.close();
    w.focus();
    // Give the logos and font time to load before the print dialog opens
    setTimeout(() => w.print(), 1000);
}