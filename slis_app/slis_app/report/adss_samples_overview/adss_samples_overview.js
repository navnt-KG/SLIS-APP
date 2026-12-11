
// Copyright (c) 2026, navaneeth and contributors
// For license information, please see license.txt

const ADSS_REPORT_NAME = "ADSS Samples Overview";
const ADSS_CLASS = "adss-overview-report";

frappe.query_reports[ADSS_REPORT_NAME] = {

    filters: [
        {
            fieldname: "district",
            label: __("District"),
            fieldtype: "Link",
            options: "District",
            reqd: 1
        },
        {
            fieldname: "from_date",
            label: __("From Date"),
            fieldtype: "Date",
            default: frappe.datetime.add_months(
                frappe.datetime.get_today(),
                -11
            ),
            reqd: 1
        },
        {
            fieldname: "to_date",
            label: __("To Date"),
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 1
        }
    ],

    onload: function (report) {

        // -------------------------------------------------
        // REPORT-SPECIFIC STYLING
        // -------------------------------------------------

        const $page = $(report.page.wrapper);
        $page.addClass(ADSS_CLASS);

        if (!window.__adss_route_bound) {
            window.__adss_route_bound = true;

            frappe.router.on("change", () => {
                const route = frappe.get_route();

                if (
                    !(route[0] === "query-report" &&
                    route[1] === ADSS_REPORT_NAME)
                ) {
                    $("." + ADSS_CLASS).removeClass(ADSS_CLASS);
                }
            });
        }

        $page.addClass(ADSS_CLASS);

        frappe.dom.set_style(`
            /* ---------- Fully white page body ---------- */
            .${ADSS_CLASS},
            .${ADSS_CLASS} .page-body,
            .${ADSS_CLASS} .page-content,
            .${ADSS_CLASS} .layout-main,
            .${ADSS_CLASS} .layout-main-section,
            .${ADSS_CLASS} .layout-main-section-wrapper,
            .${ADSS_CLASS} .report-wrapper,
            .${ADSS_CLASS} .page-form,
            .${ADSS_CLASS} .standard-filter-section {
                background: #ffffff !important;
                background-image: none !important;
            }

            /* ---------- Hint text / message ---------- */
            .${ADSS_CLASS} .report-message,
            .${ADSS_CLASS} .form-message,
            .${ADSS_CLASS} .text-muted {
                color: #374151 !important;
            }

            /* ---------- KPI summary ---------- */
            .${ADSS_CLASS} .report-summary {
                background: #ffffff !important;
                border: 1px solid #e5e7eb !important;
                border-radius: 12px !important;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05) !important;
            }

            .${ADSS_CLASS} .report-summary .summary-title {
                color: #374151 !important;
            }

            /* ---------- Chart card ---------- */
            .${ADSS_CLASS} .chart-wrapper,
            .${ADSS_CLASS} .report-chart,
            .${ADSS_CLASS} .chart-container,
            .${ADSS_CLASS} .frappe-chart,
            .${ADSS_CLASS} .chart-container svg,
            .${ADSS_CLASS} .frappe-chart svg {
                background: #ffffff !important;
                background-image: none !important;
            }

            .${ADSS_CLASS} .chart-wrapper,
            .${ADSS_CLASS} .report-chart {
                padding: 24px !important;
                border: 1px solid #e5e7eb !important;
                border-radius: 12px !important;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05) !important;
                margin: 16px 0 24px 0 !important;
            }

            /* Axis labels, legend text, grid lines */
            .${ADSS_CLASS} .chart-container text,
            .${ADSS_CLASS} .chart-container .chart-legend text,
            .${ADSS_CLASS} .chart-container .y.axis text,
            .${ADSS_CLASS} .chart-container .x.axis text {
                fill: #1f2937 !important;
                font-weight: 500 !important;
            }

            .${ADSS_CLASS} .chart-container .chart-legend text {
                font-size: 12px !important;
            }

            .${ADSS_CLASS} .chart-container .y.axis .line-horizontal,
            .${ADSS_CLASS} .chart-container .x.axis .line-vertical,
            .${ADSS_CLASS} .chart-container .graph-svg-tip + svg line {
                stroke: #e5e7eb !important;
            }

            .${ADSS_CLASS} .chart-container path[stroke] {
                stroke-width: 2.5px;
            }

            /* ---------- Data table ---------- */
            .${ADSS_CLASS} .datatable,
            .${ADSS_CLASS} .dt-scrollable,
            .${ADSS_CLASS} .dt-header,
            .${ADSS_CLASS} .dt-body,
            .${ADSS_CLASS} .dt-cell {
                background: #ffffff !important;
            }

            .${ADSS_CLASS} .datatable {
                border: 1px solid #e5e7eb !important;
                border-radius: 12px !important;
                overflow: hidden;
            }

            .${ADSS_CLASS} .dt-cell--header {
                background: #f3f4f6 !important;
                color: #111827 !important;
                font-weight: 600 !important;
            }
        `, "adss-overview-style");


        // -------------------------------------------------
        // PRINT REPORT BUTTON
        // -------------------------------------------------

        report.page.add_inner_button(
            __("Print Report"),
            function () {

                const data = report.data || [];
                const columns = report.columns || [];

                if (!data.length) {
                    frappe.msgprint(__("No data to print"));
                    return;
                }

                // Selected filters
                const district = report.get_filter_value("district");
                const from_date = report.get_filter_value("from_date");
                const to_date = report.get_filter_value("to_date");

                // Fetch organisation details
                frappe.call({
                    method: "frappe.client.get_value",
                    args: {
                        doctype: "Employee",
                        filters: {
                            user_id: frappe.session.user
                        },
                        fieldname: [
                            "custom_lab_name",
                            "custom_district_office_name"
                        ]
                    },

                    callback: function (r) {

                        let org_name =
                            "Soil Laboratory Information System";

                        if (r && r.message) {
                            org_name =
                                r.message.custom_lab_name ||
                                r.message.custom_district_office_name ||
                                org_name;
                        }

                        // -----------------------------------------
                        // HELPER FUNCTIONS
                        // -----------------------------------------

                        function escapeHTML(value) {
                            return String(value ?? "")
                                .replace(/&/g, "&amp;")
                                .replace(/</g, "&lt;")
                                .replace(/>/g, "&gt;")
                                .replace(/"/g, "&quot;")
                                .replace(/'/g, "&#039;");
                        }

                        function formatDate(date) {
                            if (!date) return "";
                            return frappe.datetime.str_to_user(date);
                        }

                        const currentDate = new Date().toLocaleDateString(
                            "en-GB",
                            {
                                day: "2-digit",
                                month: "2-digit",
                                year: "numeric"
                            }
                        );

                        const reportTitle = ADSS_REPORT_NAME;

                        // -----------------------------------------
                        // CALCULATE KPI TOTALS
                        // -----------------------------------------

                        const totals = {
                            samples_received: 0,
                            samples_tested: 0,
                            results_published: 0,
                            pending_samples: 0
                        };

                        data.forEach(row => {

                            totals.samples_received +=
                                Number(row.samples_received || 0);

                            totals.samples_tested +=
                                Number(row.samples_tested || 0);

                            totals.results_published +=
                                Number(row.results_published || 0);

                            totals.pending_samples +=
                                Number(row.pending_samples || 0);

                        });

                        // -----------------------------------------
                        // KPI SUMMARY HTML
                        // -----------------------------------------

                        const summaryHTML = `
                            <div class="summary-container">

                                <div class="summary-card">
                                    <div class="summary-label">
                                        Samples Received
                                    </div>
                                    <div class="summary-value">
                                        ${totals.samples_received}
                                    </div>
                                </div>

                                <div class="summary-card">
                                    <div class="summary-label">
                                        Samples Tested
                                    </div>
                                    <div class="summary-value">
                                        ${totals.samples_tested}
                                    </div>
                                </div>

                                <div class="summary-card">
                                    <div class="summary-label">
                                        Results Published
                                    </div>
                                    <div class="summary-value">
                                        ${totals.results_published}
                                    </div>
                                </div>

                                <div class="summary-card">
                                    <div class="summary-label">
                                        Pending Samples
                                    </div>
                                    <div class="summary-value">
                                        ${totals.pending_samples}
                                    </div>
                                </div>

                            </div>
                        `;

                        // -----------------------------------------
                        // TABLE HEADERS
                        // -----------------------------------------

                        const headersHTML = columns.map(col => `
                            <th>
                                ${escapeHTML(col.label || col.fieldname)}
                            </th>
                        `).join("");

                        // -----------------------------------------
                        // TABLE ROWS
                        // -----------------------------------------

                        const rowsHTML = data.map(row => {

                            const cells = columns.map(col => {

                                let value = row[col.fieldname];

                                if (
                                    value === undefined ||
                                    value === null
                                ) {
                                    value = "";
                                }

                                if (typeof value === "string") {
                                    value = value.replace(
                                        /<[^>]*>?/gm,
                                        ""
                                    );
                                }

                                return `
                                    <td>
                                        ${escapeHTML(value)}
                                    </td>
                                `;

                            }).join("");

                            return `<tr>${cells}</tr>`;

                        }).join("");

                        // -----------------------------------------
                        // OPEN PRINT WINDOW
                        // -----------------------------------------

                        const printWindow = window.open("", "_blank");

                        if (!printWindow) {
                            frappe.msgprint(
                                __("Please allow pop-ups to print this report.")
                            );
                            return;
                        }

                        printWindow.document.write(`

                            <!DOCTYPE html>
                            <html>

                            <head>

                                <title>${escapeHTML(reportTitle)}</title>

                                <link
                                    rel="stylesheet"
                                    href="/assets/frappe/css/desk.min.css"
                                >

                                <style>

                                    @page {
                                        size: A4 landscape;
                                        margin: 15mm;
                                    }

                                    body {
                                        font-family: Arial, sans-serif;
                                        padding: 20px;
                                        color: #000;
                                        background: #fff;
                                    }

                                    .header-container {
                                        display: flex;
                                        align-items: center;
                                        justify-content: space-between;
                                        border-bottom: 2px solid #000;
                                        padding-bottom: 15px;
                                        margin-bottom: 20px;
                                    }

                                    .logo-left,
                                    .logo-right {
                                        width: 70px;
                                        height: auto;
                                        object-fit: contain;
                                    }

                                    .header-text {
                                        text-align: center;
                                        flex-grow: 1;
                                        margin: 0 15px;
                                    }

                                    .header-text h3 {
                                        margin: 0;
                                        font-size: 18px;
                                        font-weight: bold;
                                    }

                                    .header-text .ml-text {
                                        font-size: 14px;
                                        margin-top: 4px;
                                        font-weight: 500;
                                    }

                                    .header-text .report-title {
                                        font-size: 15px;
                                        margin-top: 8px;
                                        font-weight: bold;
                                        text-decoration: underline;
                                    }

                                    .date-section {
                                        text-align: right;
                                        font-size: 12px;
                                        margin-bottom: 15px;
                                    }

                                    .filter-section {
                                        font-size: 13px;
                                        margin-bottom: 20px;
                                        display: flex;
                                        gap: 30px;
                                    }

                                    .summary-container {
                                        display: grid;
                                        grid-template-columns: repeat(4, 1fr);
                                        gap: 12px;
                                        margin: 20px 0;
                                    }

                                    .summary-card {
                                        border: 1px solid #ddd;
                                        border-radius: 8px;
                                        padding: 14px;
                                        text-align: center;
                                        background: #f8fafc;
                                    }

                                    .summary-label {
                                        font-size: 12px;
                                        color: #555;
                                        margin-bottom: 8px;
                                    }

                                    .summary-value {
                                        font-size: 22px;
                                        font-weight: bold;
                                        color: #111;
                                    }

                                    table {
                                        width: 100%;
                                        border-collapse: collapse;
                                        margin-top: 20px;
                                    }

                                    th {
                                        background-color: #f0f0f0;
                                        border: 1px solid #ccc;
                                        padding: 10px;
                                        text-align: left;
                                        font-size: 12px;
                                    }

                                    td {
                                        border: 1px solid #ddd;
                                        padding: 9px;
                                        font-size: 12px;
                                    }

                                    tbody tr:nth-child(even) {
                                        background-color: #fafafa;
                                    }

                                    .footer {
                                        margin-top: 25px;
                                        text-align: right;
                                        font-size: 10px;
                                        color: #777;
                                    }

                                    @media print {
                                        body {
                                            -webkit-print-color-adjust: exact;
                                            print-color-adjust: exact;
                                        }

                                        thead {
                                            display: table-header-group;
                                        }

                                        tr {
                                            page-break-inside: avoid;
                                        }
                                    }

                                </style>

                            </head>

                            <body>

                                <div class="header-container">

                                    <img
                                        src="/files/Slis_logo.png"
                                        class="logo-left"
                                        alt="SLIS Logo"
                                    >

                                    <div class="header-text">

                                        <h3>
                                            ${escapeHTML(org_name)}
                                        </h3>

                                        <div class="ml-text">
                                            മണ്ണ് പര്യവേക്ഷണ മണ്ണ് സംരക്ഷണ വകുപ്പ്

                                            <br>
                                            കേരള സർക്കാർ
                                        </div>

                                        <div class="report-title">
                                            ${escapeHTML(reportTitle)}
                                        </div>

                                    </div>

                                    <img
                                        src="/files/kerala_govt_logo.png"
                                        class="logo-right"
                                        alt="Kerala Government Logo"
                                    >

                                </div>

                                <div class="date-section">
                                    <strong>Printed Date:</strong>
                                    ${currentDate}
                                </div>

                                <div class="filter-section">

                                    <div>
                                        <strong>District:</strong>
                                        ${escapeHTML(district)}
                                    </div>

                                    <div>
                                        <strong>From Date:</strong>
                                        ${escapeHTML(formatDate(from_date))}
                                    </div>

                                    <div>
                                        <strong>To Date:</strong>
                                        ${escapeHTML(formatDate(to_date))}
                                    </div>

                                </div>

                                ${summaryHTML}

                                <table>

                                    <thead>
                                        <tr>
                                            ${headersHTML}
                                        </tr>
                                    </thead>

                                    <tbody>
                                        ${rowsHTML}
                                    </tbody>

                                </table>

                                <div class="footer">
                                    Generated through Soil Laboratory
                                    Information System
                                </div>

                            </body>

                            </html>

                        `);

                        printWindow.document.close();

                        // Wait for logos and styles before printing
                        setTimeout(() => {
                            printWindow.focus();
                            printWindow.print();
                        }, 800);

                    }
                });

            }
        );

    }
};
