// =========================================================
// slis_app - HIDE ITEMS IN THE LIST VIEW "ACTIONS" MENU
//
// 1. HIDE_EVERYWHERE      -> hidden in every list view
// 2. SHOW_ONLY_IN         -> hidden everywhere EXCEPT the listed doctypes
// =========================================================
(function () {
    "use strict";

    const FLAG = "__slis_app_hide_list_actions_v1";
    if (window[FLAG]) return;
    window[FLAG] = true;

    // Hidden in all list views
    const HIDE_EVERYWHERE = [
        "Apply Assignment Rule",
        "Add Tags",
        "Print",
        "Export",
    ];

    // Visible only in these doctypes, hidden everywhere else
    const SHOW_ONLY_IN = {
        "Assign To": ["Soil Sample Collection"],
        "Clear Assignment": ["Soil Sample Collection"],
    };

    console.info("[slis_app] Hide list Actions loaded");

    function hideItem(el) {
        const target = $(el).closest("li");
        const node = target.length ? target[0] : el;
        node.style.setProperty("display", "none", "important");
    }

    function showItem(el) {
        const target = $(el).closest("li");
        const node = target.length ? target[0] : el;
        node.style.removeProperty("display");
    }

    function sync() {
        if (!window.frappe || !frappe.get_route) return;

        const route = frappe.get_route();

        // only on list views: /app/<doctype> or /app/<doctype>/view/...
        if (!route || route[0] !== "List") return;

        const doctype = route[1];

        $(".page-actions .actions-btn-group .dropdown-menu .dropdown-item")
            .each(function () {
                const label = $(this).text().trim();

                if (HIDE_EVERYWHERE.indexOf(label) !== -1) {
                    hideItem(this);
                    return;
                }

                if (Object.prototype.hasOwnProperty.call(SHOW_ONLY_IN, label)) {
                    if (SHOW_ONLY_IN[label].indexOf(doctype) === -1) {
                        hideItem(this);
                    } else {
                        showItem(this);
                    }
                }
            });
    }

    window.setInterval(sync, 300);
    sync();
})();