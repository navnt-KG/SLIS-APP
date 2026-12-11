// =========================================================
// slis_app - HIDE "ACTIONS" BUTTON ON CUSTOM REPORTS
//
// Add or remove report names in REPORTS.
// Set HIDE_ON_ALL_REPORTS = true to hide it on every report.
// =========================================================
(function () {
    "use strict";

    const FLAG = "__slis_app_hide_report_actions_v1";
    if (window[FLAG]) return;
    window[FLAG] = true;

    const HIDE_ON_ALL_REPORTS = false;

    const REPORTS = [
        "Sample Status",
        "Soil Sample Client Summary",
        "Soil Sample Scheme Summary",
        "Assignment Pending Report",
        "Narrative Progress Report",
        "RA Wise Report",
        "Lab Wise Sample Status Report",
        "Campaign Wise Samples Report",
        "Panchayath Scheme Wise Samples",
        "ADSS Samples Overview",
        "Soil Sample Life Cycle Report",
        "Defective Sample Report"

    ];

    const STYLE_ID = "slis-app-hide-report-actions";

    console.info("[slis_app] Hide report Actions loaded");

    function sync() {
        const path = decodeURIComponent(window.location.pathname);

        // report name = text right after /query-report/
        const match = path.match(/\/query-report\/([^/?#]+)/);
        const name = match ? match[1] : "";

        const onReport = HIDE_ON_ALL_REPORTS
            ? name !== ""
            : REPORTS.indexOf(name) !== -1;

        const existing = document.getElementById(STYLE_ID);

        if (onReport && !existing) {
            const style = document.createElement("style");
            style.id = STYLE_ID;
            style.textContent =
                ".inner-group-button[data-label='Actions'] " +
                "{ display: none !important; }";
            document.head.appendChild(style);
        } else if (!onReport && existing) {
            existing.remove();
        }
    }

    window.setInterval(sync, 300);
    sync();
})();