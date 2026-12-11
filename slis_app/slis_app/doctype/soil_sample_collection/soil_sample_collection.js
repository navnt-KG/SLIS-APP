
// // =========================
// // FORM EVENTS
// // =========================
// frappe.ui.form.on("Soil Sample Collection", {
//     refresh(frm) {

//         // Top-center alert CSS
//         if (!$("#top-center-alert-style").length) {
//             $("head").append(`
//                 <style id="top-center-alert-style">
//                     .alert-container {
//                         top: 70px !important;
//                         left: 50% !important;
//                         right: auto !important;
//                         bottom: auto !important;
//                         transform: translateX(-50%) !important;
//                     }
//                 </style>
//             `);
//         }

//         console.log("Backend JS loaded");

//         // Remove default Save button
//         frm.page.clear_primary_action();

//         // ── Download Template Button ───────────────────────────────
//         if (
//             !frm.is_new() &&
//             frm.doc.sample_data &&
//             frm.doc.sample_data.length > 0
//         ) {

//             // Show Download Template only for Soil Intaker L2
//             if (frappe.user.has_role("Soil Intaker L2")||
//                 (frappe.user.has_role("Soil Intaker L1"))) {
//                 frm.add_custom_button(
//                     __("Download Template"),
//                     function () {

//                         // Check Save Table Data
//                         if (cint(frm.doc.table_data_saved) !== 1) {

//                             frappe.msgprint({
//                                 title: __("Save Table Data Required"),
//                                 indicator: "orange",
//                                 message: __(
//                                     "You need to click Save Table Data before downloading the template."
//                                 )
//                             });

//                             return;
//                         }

//                         // Download regardless of status
//                         export_template(frm);
//                     }
//                 );
//             }

//             frm.add_custom_button(
//                 __("Import Template"),
//                 function () {
//                     import_template(frm);
//                 }
//             );
//         }



//         // Hide Print icon and three-dot menu for everyone except Administrator
// if (frappe.session.user !== "Administrator") {
//     frm.page.menu_btn_group.hide();

//     frm.page.icon_group
//         .find('use[href="#icon-printer"]')
//         .closest("button")
//         .hide();
// }



//         // // ── Add Sample Button ─────────────────────────────────────
//         // if (!frm.is_new() && frm.doc.docstatus === 0) {
//         //     frm.add_custom_button(
//         //         __("Add Sample"),
//         //         function () {
//         //             frappe.new_doc(
//         //                 "Soil Sample Collection",
//         //                 {
//         //                     client: frm.doc.client,
//         //                     reference_name:
//         //                         frm.doc.reference_name
//         //                 }
//         //             );
//         //         }
//         //     );
//         // }

//         // ── Move to Test Button ───────────────────────────────────
//         if (false) {
//             frm.add_custom_button(
//                 __("Move to Test"),
//                 () => {

//                     console.log(
//                         "Move to Test clicked"
//                     );

//                     // Validation
//                     if (
//                         ["Department", "Consultancy"]
//                             .includes(
//                                 frm.doc.client_type
//                             ) &&
//                         frm.doc.is_master_sample
//                     ) {

//                         frappe.msgprint({
//                             title:
//                                 __("Selection Not Allowed"),
//                             indicator:
//                                 "orange",
//                             message:
//                                 __(
//                                     "Only generated samples can be moved to test for Department and Consultancy clients."
//                                 )
//                         });

//                         return;
//                     }

//                     // Status guard
//                     if (
//                         frm.doc.status !==
//                         "With Research Assistant"
//                     ) {

//                         frappe.msgprint({
//                             title:
//                                 __("Status Error"),
//                             indicator:
//                                 "red",
//                             message:
//                                 __(
//                                     "Either not assigned/ Completed!"
//                                 )
//                         });

//                         return;
//                     }

//                     // Duplicate check
//                     frappe.call({
//                         method:
//                             "frappe.client.get_list",

//                         args: {
//                             doctype:
//                                 "Soil Test Result",

//                             filters: {
//                                 main_sample_id:
//                                     frm.doc.name
//                             },

//                             fields: ["name"],
//                             limit_page_length: 1
//                         },

//                         callback: function (r) {

//                             console.log(
//                                 "API Response:",
//                                 r
//                             );

//                             if (
//                                 r &&
//                                 r.message &&
//                                 r.message.length > 0
//                             ) {

//                                 let existing_name =
//                                     r.message[0].name;

//                                 frappe.confirm(
//                                     `Soil Test Result already exists (${existing_name})<br><br>Open existing record?`,

//                                     function () {
//                                         frappe.set_route(
//                                             "Form",
//                                             "Soil Test Result",
//                                             existing_name
//                                         );
//                                     },

//                                     function () {}
//                                 );

//                             } else {

//                                 create_test_result(
//                                     frm
//                                 );

//                             }
//                         },

//                         error: function () {

//                             create_test_result(
//                                 frm
//                             );

//                         }
//                     });

//                 }
//             ).addClass("btn-primary");
//         }
//     }
// });


// // =========================
// // IMPORT TEMPLATE
// // =========================
// async function import_template(frm) {

//     await frappe.require(
//         "/assets/slis_app/js/xlsx.full.min.js"
//     );

//     let input =
//         $('<input type="file" accept=".xlsx,.xls">');

//     input.on(
//         "change",
//         function (e) {

//             let file =
//                 e.target.files[0];

//             if (!file)
//                 return;

//             let reader =
//                 new FileReader();

//             reader.onload =
//                 function (evt) {

//                     let workbook =
//                         XLSX.read(
//                             evt.target.result,
//                             {
//                                 type: "binary"
//                             }
//                         );

//                     let sheet =
//                         workbook.Sheets[
//                             workbook.SheetNames[0]
//                         ];

//                     let rows =
//                         XLSX.utils
//                             .sheet_to_json(
//                                 sheet,
//                                 {
//                                     defval: ""
//                                 }
//                             );

//                     fill_table_from_excel(
//                         frm,
//                         rows
//                     );
//                 };

//             reader.readAsBinaryString(
//                 file
//             );
//         }
//     );

//     input.click();
// }


// // --------------------------------------
// // previously commented out part...
// // --------------------------------------


// // function fill_table_from_excel(
// //     frm,
// //     rows
// // ) {

// //     rows.forEach(
// //         excel_row => {

// //             let lab_code =
// //                 excel_row["Lab Code"];

// //             if (!lab_code)
// //                 return;

// //             let tr =
// //                 frm.fields_dict.html
// //                     .$wrapper
// //                     .find("tbody tr")
// //                     .filter(function () {

// //                         let td_index =
// //                             $(this)
// //                                 .find("td")
// //                                 .length > 2
// //                                 ? 1
// //                                 : 0;

// //                         return (
// //                             $(this)
// //                                 .find("td")
// //                                 .eq(td_index)
// //                                 .text()
// //                                 .trim() ===
// //                             lab_code
// //                         );
// //                     });

// //             if (!tr.length)
// //                 return;

// //             tr.find(".test-input")
// //                 .each(function () {

// //                     let input =
// //                         $(this);

// //                     let test =
// //                         input.data(
// //                             "test"
// //                         );

// //                     if (
// //                         excel_row[test] !==
// //                         undefined
// //                     ) {

// //                         input.val(
// //                             excel_row[
// //                                 test
// //                             ]
// //                         );

// //                     }
// //                 });
// //         }
// //     );

// //     frappe.show_alert({
// //         message:
// //             "Excel imported successfully. Click Save Table Data.",
// //         indicator:
// //             "green"
// //     });
// // }

// // --------------------------------------
// // till here commented out 
// // --------------------------------------



// function fill_table_from_excel(frm, rows) {

//     const norm = s =>
//         String(s === undefined || s === null ? "" : s)
//             .replace(/\s+/g, " ")
//             .trim();

//     const $wrapper = frm.fields_dict.html.$wrapper;

//     // Header texts of the HTML table
//     const headers = [];
//     $wrapper.find("thead th").each(function () {
//         headers.push(norm($(this).text()));
//     });

//     const idx_sample = headers.indexOf("Sample ID");
//     const idx_lab = headers.indexOf("Lab Code");
//     const idx_ref = headers.indexOf("Reference Name");

//     const $trs = $wrapper.find("tbody tr");

//     const cell_text = (tr, idx) =>
//         idx < 0 ? "" : norm($(tr).find("td").eq(idx).text());

//     let updated = 0;

//     rows.forEach((raw_row, row_no) => {

//         // Normalise Excel header keys
//         const excel_row = {};
//         Object.keys(raw_row).forEach(k => {
//             excel_row[norm(k)] = raw_row[k];
//         });

//         const sample_id = norm(excel_row["Sample ID"]);
//         const lab_code = norm(excel_row["Lab Code"]);
//         const ref_name = norm(excel_row["Reference Name"]);

//         let matches = $();

//         // 1) Match by Sample ID (unique)
//         if (sample_id && idx_sample >= 0) {
//             matches = $trs.filter(function () {
//                 return cell_text(this, idx_sample) === sample_id;
//             });
//         }

//         // 2) Match by Lab Code (+ Reference Name)
//         if (matches.length !== 1 && lab_code && idx_lab >= 0) {
//             matches = $trs.filter(function () {
//                 return cell_text(this, idx_lab) === lab_code;
//             });

//             if (matches.length > 1 && ref_name && idx_ref >= 0) {
//                 matches = matches.filter(function () {
//                     return cell_text(this, idx_ref) === ref_name;
//                 });
//             }
//         }

//         // 3) Still ambiguous / not found -> use row order
//         if (matches.length !== 1) {
//             matches = $trs.eq(row_no);
//         }

//         if (!matches.length) return;

//         // Fill every input by its column header
//         let filled = false;

//         matches.find("td").each(function (col) {

//             const header = headers[col];

//             if (
//                 !header ||
//                 header === "Sample ID" ||
//                 header === "Lab Code" ||
//                 header === "Reference Name"
//             ) {
//                 return;
//             }

//             const value = excel_row[header];

//             if (value === undefined || norm(value) === "") return;

//             const $input = $(this).find("input, select, textarea").first();

//             if (!$input.length) return;

//             $input.val(value).trigger("input").trigger("change");
//             filled = true;
//         });

//         if (filled) updated++;
//     });

//     frappe.show_alert({
//         message: updated
//             ? __("Excel imported for {0} row(s). Click Save Table Data.", [updated])
//             : __("No matching rows/values found in the Excel file."),
//         indicator: updated ? "green" : "orange"
//     }, 7);
// }



// // =========================
// // DOWNLOAD TEMPLATE
// // =========================
// async function export_template(frm) {

//     console.log("Download Template Clicked");

//     await frappe.require(
//         "/assets/slis_app/js/xlsx.full.min.js"
//     );

//     frappe.show_alert({
//         message: __("Preparing template download..."),
//         indicator: "blue"
//     });

//     let client_type =
//         (frm.doc.client_type || "")
//             .toLowerCase()
//             .trim();

//     let is_consultancy =
//         client_type === "consultancy";

//     // Header
//     let headers = [];

//     if (!is_consultancy) {
//         headers.push("Sample ID");
//     }

//     headers.push("Lab Code");

//     if (is_consultancy) {
//         headers.push("Reference Name");
//     }

//     // HTML table-il already kaanunna test names edukkuka
//     frm.fields_dict.html.$wrapper
//         .find("thead th")
//         .each(function (index) {

//             let text =
//                 $(this).text().trim();

//             if (
//                 text !== "Sample ID" &&
//                 text !== "Lab Code" &&
//                 text !== "Reference Name"
//             ) {
//                 headers.push(text);
//             }
//         });

//     let data = [headers];

//     // Rows
//     (frm.doc.sample_data || []).forEach(
//         row => {

//             let row_data = [];

//             if (!is_consultancy) {
//                 row_data.push(
//                     row.sample_id || ""
//                 );
//             }

//             row_data.push(
//                 row.lab_code || ""
//             );

//             if (is_consultancy) {
//                 row_data.push(
//                     row.reference_name || ""
//                 );
//             }

//             // Empty cells for test values
//             for (
//                 let i =
//                     headers.length -
//                     row_data.length;
//                 i > 0;
//                 i--
//             ) {
//                 row_data.push("");
//             }

//             data.push(row_data);
//         }
//     );

//     const ws =
//         XLSX.utils
//             .aoa_to_sheet(data);

//     const wb =
//         XLSX.utils
//             .book_new();

//     XLSX.utils
//         .book_append_sheet(
//             wb,
//             ws,
//             "Sample Data"
//         );

//     XLSX.writeFile(
//         wb,
//         `${frm.doc.name}_Template.xlsx`
//     );

//     frappe.show_alert({
//         message:
//             __("Template downloaded successfully"),
//         indicator:
//             "green"
//     }, 5);
// }


// // =========================
// // CREATE SOIL TEST RESULT
// // =========================
// async function create_test_result(frm) {

//     await frappe.model.with_doctype(
//         "Soil Test Result"
//     );

//     let new_doc =
//         frappe.model.get_new_doc(
//             "Soil Test Result"
//         );

//     // Existing create_test_result code
//     // ivide ningalude current code
//     // exact aayi continue cheyyuka
// }


// // =========================
// // LIST VIEW SETTINGS
// // =========================
// frappe.listview_settings[
//     "Soil Sample Collection"
// ] = {

//     onload(listview) {

//         listview.filter_area.add([
//             [
//                 "Soil Sample Collection",
//                 "is_generated_sample",
//                 "=",
//                 1
//             ]
//         ]);

//         setTimeout(function () {
//             $('[data-label="New"]').hide();
//         }, 300);

//     }
// };


// // =========================
// // GENERATED SAMPLE SETTINGS
// // =========================
// frappe.ui.form.on('Soil Sample Collection', {

//     onload_post_render: function(frm) {

//         // If this is a generated variant loaded from database
//         if (frm.doc.is_generated_sample && !frm.is_new()) {

//             // 1. Force Frappe dirty flag to false
//             frm.doc.__unsaved = 0;

//             // 2. Clear changed fields tracking list
//             frm.clear_custom_buttons();

//             // 3. Update page indicators to Saved state
//             frm.dirty(false);

//             frm.page.clear_indicator();

//             if (frm.doc.workflow_state) {
//                 frm.page.set_indicator(frm.doc.workflow_state, 'blue');
//             } else {
//                 frm.page.set_indicator('Saved', 'green');
//             }
//         }
//     },

//     refresh: function(frm) {

//         if (frm.doc.is_generated_sample && !frm.is_new()) {

//             // Prevent dynamic form field script triggers from marking unsaved
//             setTimeout(function() {

//                 if (frm.doc.__unsaved) {
//                     frm.doc.__unsaved = 0;
//                     frm.dirty(false);
//                 }

//             }, 300);
//         }
//     }
// });










































// // =========================
// // FORM EVENTS
// // =========================
// frappe.ui.form.on("Soil Sample Collection", {
//     refresh(frm) {

//         // Top-center alert CSS
//         if (!$("#top-center-alert-style").length) {
//             $("head").append(`
//                 <style id="top-center-alert-style">
//                     .alert-container {
//                         top: 70px !important;
//                         left: 50% !important;
//                         right: auto !important;
//                         bottom: auto !important;
//                         transform: translateX(-50%) !important;
//                     }
//                 </style>
//             `);
//         }

//         console.log("Backend JS loaded");

//         // Remove default Save button
//         frm.page.clear_primary_action();

//         // ── GROUP 1: Download Template  |  STANDALONE: Import Template Data ──
//         if (
//             !frm.is_new() &&
//             frm.doc.sample_data &&
//             frm.doc.sample_data.length > 0
//         ) {

//             // Show Download Template only for Soil Intaker L2
//             if (frappe.user.has_role("Soil Intaker L2")) {
//                 frm.add_custom_button(
//                     __("Download Template"),
//                     function () {

//                         // Check Save Table Data
//                         if (cint(frm.doc.table_data_saved) !== 1) {

//                             frappe.msgprint({
//                                 title: __("Save Table Data Required"),
//                                 indicator: "orange",
//                                 message: __(
//                                     "You need to click Save Table Data before downloading the template."
//                                 )
//                             });

//                             return;
//                         }

//                         // Download regardless of status
//                         export_template(frm);
//                     },
//                     __("Download")
//                 );
//             }

//             // Import Template Data (standalone button, no group)
//             frm.add_custom_button(
//                 __("Import Template Data"),
//                 function () {
//                     import_template(frm);
//                 }
//             );
//         }

//         frm.page.clear_primary_action();

//         // Hide Print icon and three-dot menu for everyone except Administrator
//         if (frappe.session.user !== "Administrator") {
//             frm.page.menu_btn_group.hide();

//             frm.page.icon_group
//                 .find('use[href="#icon-printer"]')
//                 .closest("button")
//                 .hide();
//         }

//         // Arrange toolbar: Download -> Table Formation -> Import Template Data
//         // (buttons come from several scripts, so we order them after all have loaded)
//         setTimeout(function () {
//             reorder_toolbar_buttons(frm);
//         }, 600);

//         // ── Move to Test Button ───────────────────────────────────
//         if (false) {
//             frm.add_custom_button(
//                 __("Move to Test"),
//                 () => {

//                     console.log(
//                         "Move to Test clicked"
//                     );

//                     // Validation
//                     if (
//                         ["Department", "Consultancy"]
//                             .includes(
//                                 frm.doc.client_type
//                             ) &&
//                         frm.doc.is_master_sample
//                     ) {

//                         frappe.msgprint({
//                             title:
//                                 __("Selection Not Allowed"),
//                             indicator:
//                                 "orange",
//                             message:
//                                 __(
//                                     "Only generated samples can be moved to test for Department and Consultancy clients."
//                                 )
//                         });

//                         return;
//                     }

//                     // Status guard
//                     if (
//                         frm.doc.status !==
//                         "With Research Assistant"
//                     ) {

//                         frappe.msgprint({
//                             title:
//                                 __("Status Error"),
//                             indicator:
//                                 "red",
//                             message:
//                                 __(
//                                     "Either not assigned/ Completed!"
//                                 )
//                         });

//                         return;
//                     }

//                     // Duplicate check
//                     frappe.call({
//                         method:
//                             "frappe.client.get_list",

//                         args: {
//                             doctype:
//                                 "Soil Test Result",

//                             filters: {
//                                 main_sample_id:
//                                     frm.doc.name
//                             },

//                             fields: ["name"],
//                             limit_page_length: 1
//                         },

//                         callback: function (r) {

//                             console.log(
//                                 "API Response:",
//                                 r
//                             );

//                             if (
//                                 r &&
//                                 r.message &&
//                                 r.message.length > 0
//                             ) {

//                                 let existing_name =
//                                     r.message[0].name;

//                                 frappe.confirm(
//                                     `Soil Test Result already exists (${existing_name})<br><br>Open existing record?`,

//                                     function () {
//                                         frappe.set_route(
//                                             "Form",
//                                             "Soil Test Result",
//                                             existing_name
//                                         );
//                                     },

//                                     function () {}
//                                 );

//                             } else {

//                                 create_test_result(
//                                     frm
//                                 );

//                             }
//                         },

//                         error: function () {

//                             create_test_result(
//                                 frm
//                             );

//                         }
//                     });

//                 }
//             ).addClass("btn-primary");
//         }
//     }
// });


// // =========================
// // TOOLBAR ORDER HELPER
// // Order: Download, Table Formation, Import Template Data
// // Safe: wrapped in try/catch, so it can never break the form.
// // =========================
// function reorder_toolbar_buttons(frm) {
//     try {
//         const order = [
//             __("Download"),
//             __("Table Formation"),
//             __("Import Template Data")
//         ];

//         const $bar = frm.page.inner_toolbar;
//         if (!$bar || !$bar.length) return;

//         const found = {};

//         $bar.children().each(function () {
//             const $el = $(this);
//             const $btn = $el.is("button")
//                 ? $el
//                 : $el.children("button").first();

//             const label = ($btn.text() || "").trim();

//             if (order.includes(label)) {
//                 found[label] = $el;
//             }
//         });

//         order.slice().reverse().forEach(function (label) {
//             if (found[label]) {
//                 $bar.prepend(found[label]);
//             }
//         });

//     } catch (e) {
//         console.warn("Toolbar reorder skipped:", e);
//     }
// }


// // =========================
// // IMPORT TEMPLATE
// // =========================
// async function import_template(frm) {

//     await frappe.require(
//         "/assets/slis_app/js/xlsx.full.min.js"
//     );

//     let input =
//         $('<input type="file" accept=".xlsx,.xls">');

//     input.on(
//         "change",
//         function (e) {

//             let file =
//                 e.target.files[0];

//             if (!file)
//                 return;

//             let reader =
//                 new FileReader();

//             reader.onload =
//                 function (evt) {

//                     let workbook =
//                         XLSX.read(
//                             evt.target.result,
//                             {
//                                 type: "binary"
//                             }
//                         );

//                     let sheet =
//                         workbook.Sheets[
//                             workbook.SheetNames[0]
//                         ];

//                     let rows =
//                         XLSX.utils
//                             .sheet_to_json(
//                                 sheet,
//                                 {
//                                     defval: ""
//                                 }
//                             );

//                     fill_table_from_excel(
//                         frm,
//                         rows
//                     );
//                 };

//             reader.readAsBinaryString(
//                 file
//             );
//         }
//     );

//     input.click();
// }


// function fill_table_from_excel(
//     frm,
//     rows
// ) {

//     rows.forEach(
//         excel_row => {

//             let lab_code =
//                 excel_row["Lab Code"];

//             if (!lab_code)
//                 return;

//             let tr =
//                 frm.fields_dict.html
//                     .$wrapper
//                     .find("tbody tr")
//                     .filter(function () {

//                         let td_index =
//                             $(this)
//                                 .find("td")
//                                 .length > 2
//                                 ? 1
//                                 : 0;

//                         return (
//                             $(this)
//                                 .find("td")
//                                 .eq(td_index)
//                                 .text()
//                                 .trim() ===
//                             lab_code
//                         );
//                     });

//             if (!tr.length)
//                 return;

//             tr.find(".test-input")
//                 .each(function () {

//                     let input =
//                         $(this);

//                     let test =
//                         input.data(
//                             "test"
//                         );

//                     if (
//                         excel_row[test] !==
//                         undefined
//                     ) {

//                         input.val(
//                             excel_row[
//                                 test
//                             ]
//                         );

//                     }
//                 });
//         }
//     );

//     frappe.show_alert({
//         message:
//             "Excel imported successfully. Click Save Table Data.",
//         indicator:
//             "green"
//     });
// }


// // =========================
// // DOWNLOAD TEMPLATE
// // (includes Depth, Lat and Long)
// // =========================
// async function export_template(frm) {
//     await frappe.require("/assets/slis_app/js/xlsx.full.min.js");

//     frappe.show_alert({ message: __("Preparing template download..."), indicator: "blue" });

//     const client_type = (frm.doc.client_type || "").toLowerCase().trim();
//     const is_consultancy = client_type === "consultancy";

//     // Fixed columns: [header label, child fieldname]
//     const fixed_cols = [];
//     if (!is_consultancy) fixed_cols.push(["Sample ID", "sample_id"]);
//     fixed_cols.push(["Lab Code", "lab_code"]);
//     if (is_consultancy) fixed_cols.push(["Reference Name", "reference_name"]);
//     fixed_cols.push(["Lat", "latitude"]);
//     fixed_cols.push(["Long", "longitude"]);
//     fixed_cols.push(["Depth", "depth"]);

//     const fixed_labels = [
//         "Sample ID", "Lab Code", "Reference Name", "Lat", "Long", "Depth"
//     ];

//     // Test columns from the HTML table headers
//     const test_headers = [];
//     frm.fields_dict.html.$wrapper.find("thead th").each(function () {
//         const text = $(this).text().trim();
//         if (text && !fixed_labels.includes(text)) {
//             test_headers.push(text);
//         }
//     });

//     const headers = [...fixed_cols.map(c => c[0]), ...test_headers];
//     const data = [headers];

//     (frm.doc.sample_data || []).forEach(row => {
//         const row_data = fixed_cols.map(c => row[c[1]] ?? "");

//         // Test values are left empty (template)
//         test_headers.forEach(() => row_data.push(""));

//         data.push(row_data);
//     });

//     const ws = XLSX.utils.aoa_to_sheet(data);
//     const wb = XLSX.utils.book_new();
//     XLSX.utils.book_append_sheet(wb, ws, "Sample Data");
//     XLSX.writeFile(wb, `${frm.doc.name}_Template.xlsx`);

//     frappe.show_alert({ message: __("Template downloaded successfully"), indicator: "green" }, 5);
// }


// // =========================
// // CREATE SOIL TEST RESULT
// // =========================
// async function create_test_result(frm) {

//     await frappe.model.with_doctype(
//         "Soil Test Result"
//     );

//     let new_doc =
//         frappe.model.get_new_doc(
//             "Soil Test Result"
//         );

//     // Existing create_test_result code
//     // ivide ningalude current code
//     // exact aayi continue cheyyuka
// }


// // =========================
// // LIST VIEW SETTINGS
// // =========================
// frappe.listview_settings[
//     "Soil Sample Collection"
// ] = {

//     onload(listview) {

//         listview.filter_area.add([
//             [
//                 "Soil Sample Collection",
//                 "is_generated_sample",
//                 "=",
//                 1
//             ]
//         ]);

//         setTimeout(function () {
//             $('[data-label="New"]').hide();
//         }, 300);

//     }
// };


// // =========================
// // GENERATED SAMPLE SETTINGS
// // =========================
// frappe.ui.form.on('Soil Sample Collection', {

//     onload_post_render: function(frm) {

//         // If this is a generated variant loaded from database
//         if (frm.doc.is_generated_sample && !frm.is_new()) {

//             // 1. Force Frappe dirty flag to false
//             frm.doc.__unsaved = 0;

//             // 2. Clear changed fields tracking list
//             frm.clear_custom_buttons();

//             // 3. Update page indicators to Saved state
//             frm.dirty(false);

//             frm.page.clear_indicator();

//             if (frm.doc.workflow_state) {
//                 frm.page.set_indicator(frm.doc.workflow_state, 'blue');
//             } else {
//                 frm.page.set_indicator('Saved', 'green');
//             }
//         }
//     },

//     refresh: function(frm) {

//         if (frm.doc.is_generated_sample && !frm.is_new()) {

//             // Prevent dynamic form field script triggers from marking unsaved
//             setTimeout(function() {

//                 if (frm.doc.__unsaved) {
//                     frm.doc.__unsaved = 0;
//                     frm.dirty(false);
//                 }

//             }, 300);
//         }
//     }
// });











































// // =========================
// // FORM EVENTS
// // =========================
// frappe.ui.form.on("Soil Sample Collection", {
//     refresh(frm) {

//         // Top-center alert CSS
//         if (!$("#top-center-alert-style").length) {
//             $("head").append(`
//                 <style id="top-center-alert-style">
//                     .alert-container {
//                         top: 70px !important;
//                         left: 50% !important;
//                         right: auto !important;
//                         bottom: auto !important;
//                         transform: translateX(-50%) !important;
//                     }
//                 </style>
//             `);
//         }

//         console.log("Backend JS loaded");

//         // Remove default Save button
//         frm.page.clear_primary_action();

//         // ── GROUP 1: Download Template ──
//         if (
//             !frm.is_new() &&
//             frm.doc.sample_data &&
//             frm.doc.sample_data.length > 0
//         ) {

//             // Show Download Template only for Soil Intaker L2
//             if (frappe.user.has_role("Soil Intaker L2")) {
//                 frm.add_custom_button(
//                     __("Download Template"),
//                     function () {

//                         // Check Save Table Data
//                         if (cint(frm.doc.table_data_saved) !== 1) {

//                             frappe.msgprint({
//                                 title: __("Save Table Data Required"),
//                                 indicator: "orange",
//                                 message: __(
//                                     "You need to click Save Table Data before downloading the template."
//                                 )
//                             });

//                             return;
//                         }

//                         // Download regardless of status
//                         export_template(frm);
//                     },
//                     __("Download")
//                 );
//             }

//             // Import Template Data
//             frm.add_custom_button(
//                 __("Import Template Data"),
//                 function () {
//                     import_template(frm);
//                 }
//             );
//         }

//         frm.page.clear_primary_action();

//         // Hide Print icon and three-dot menu for everyone except Administrator
//         if (frappe.session.user !== "Administrator") {
//             frm.page.menu_btn_group.hide();

//             frm.page.icon_group
//                 .find('use[href="#icon-printer"]')
//                 .closest("button")
//                 .hide();
//         }

//         // Arrange toolbar
//         setTimeout(function () {
//             reorder_toolbar_buttons(frm);
//         }, 600);

//         // ── Move to Test Button ──
//         if (false) {
//             frm.add_custom_button(
//                 __("Move to Test"),
//                 () => {

//                     console.log("Move to Test clicked");

//                     // Validation
//                     if (
//                         ["Department", "Consultancy"]
//                             .includes(frm.doc.client_type) &&
//                         frm.doc.is_master_sample
//                     ) {

//                         frappe.msgprint({
//                             title: __("Selection Not Allowed"),
//                             indicator: "orange",
//                             message: __(
//                                 "Only generated samples can be moved to test for Department and Consultancy clients."
//                             )
//                         });

//                         return;
//                     }

//                     // Status guard
//                     if (
//                         frm.doc.status !==
//                         "With Research Assistant"
//                     ) {

//                         frappe.msgprint({
//                             title: __("Status Error"),
//                             indicator: "red",
//                             message: __(
//                                 "Either not assigned/ Completed!"
//                             )
//                         });

//                         return;
//                     }

//                     // Duplicate check
//                     frappe.call({
//                         method: "frappe.client.get_list",

//                         args: {
//                             doctype: "Soil Test Result",

//                             filters: {
//                                 main_sample_id: frm.doc.name
//                             },

//                             fields: ["name"],
//                             limit_page_length: 1
//                         },

//                         callback: function (r) {

//                             console.log("API Response:", r);

//                             if (
//                                 r &&
//                                 r.message &&
//                                 r.message.length > 0
//                             ) {

//                                 let existing_name =
//                                     r.message[0].name;

//                                 frappe.confirm(
//                                     `Soil Test Result already exists (${existing_name})<br><br>Open existing record?`,

//                                     function () {
//                                         frappe.set_route(
//                                             "Form",
//                                             "Soil Test Result",
//                                             existing_name
//                                         );
//                                     },

//                                     function () {}
//                                 );

//                             } else {

//                                 create_test_result(frm);

//                             }
//                         },

//                         error: function () {
//                             create_test_result(frm);
//                         }
//                     });

//                 }
//             ).addClass("btn-primary");
//         }
//     }
// });


// // =========================
// // TOOLBAR ORDER HELPER
// // =========================
// function reorder_toolbar_buttons(frm) {
//     try {
//         const order = [
//             __("Download"),
//             __("Table Formation"),
//             __("Import Template Data")
//         ];

//         const $bar = frm.page.inner_toolbar;
//         if (!$bar || !$bar.length) return;

//         const found = {};

//         $bar.children().each(function () {
//             const $el = $(this);
//             const $btn = $el.is("button")
//                 ? $el
//                 : $el.children("button").first();

//             const label = ($btn.text() || "").trim();

//             if (order.includes(label)) {
//                 found[label] = $el;
//             }
//         });

//         order.slice().reverse().forEach(function (label) {
//             if (found[label]) {
//                 $bar.prepend(found[label]);
//             }
//         });

//     } catch (e) {
//         console.warn("Toolbar reorder skipped:", e);
//     }
// }


// // =========================
// // IMPORT TEMPLATE
// // =========================
// async function import_template(frm) {

//     await frappe.require(
//         "/assets/slis_app/js/xlsx.full.min.js"
//     );

//     let input =
//         $('<input type="file" accept=".xlsx,.xls">');

//     input.on("change", function (e) {

//         let file = e.target.files[0];

//         if (!file) return;

//         let reader = new FileReader();

//         reader.onload = function (evt) {

//             let workbook = XLSX.read(
//                 evt.target.result,
//                 {
//                     type: "binary"
//                 }
//             );

//             let sheet =
//                 workbook.Sheets[workbook.SheetNames[0]];

//             let rows = XLSX.utils.sheet_to_json(
//                 sheet,
//                 {
//                     defval: ""
//                 }
//             );

//             fill_table_from_excel(frm, rows);
//         };

//         reader.readAsBinaryString(file);
//     });

//     input.click();
// }


// function fill_table_from_excel(frm, rows) {

//     rows.forEach(excel_row => {

//         let lab_code = excel_row["Lab Code"];

//         if (!lab_code) return;

//         let tr = frm.fields_dict.html
//             .$wrapper
//             .find("tbody tr")
//             .filter(function () {

//                 let td_index =
//                     $(this).find("td").length > 2
//                         ? 1
//                         : 0;

//                 return (
//                     $(this)
//                         .find("td")
//                         .eq(td_index)
//                         .text()
//                         .trim() === lab_code
//                 );
//             });

//         if (!tr.length) return;

//         tr.find(".test-input").each(function () {

//             let input = $(this);

//             let test = input.data("test");

//             if (excel_row[test] !== undefined) {

//                 input.val(excel_row[test]);

//             }
//         });
//     });

//     frappe.show_alert({
//         message:
//             "Excel imported successfully. Click Save Table Data.",
//         indicator: "green"
//     });
// }


// // =========================
// // DOWNLOAD TEMPLATE
// // Includes Depth, Lat, Long
// // Reference Name: Farmer + Consultancy only
// // =========================
// async function export_template(frm) {

//     await frappe.require(
//         "/assets/slis_app/js/xlsx.full.min.js"
//     );

//     frappe.show_alert({
//         message: __("Preparing template download..."),
//         indicator: "blue"
//     });

//     const client_type =
//         (frm.doc.client_type || "").toLowerCase().trim();

//     const is_consultancy =
//         client_type === "consultancy";

//     // Fixed columns
//     const fixed_cols = [];

//     // Sample ID: All except Consultancy
//     if (!is_consultancy) {
//         fixed_cols.push([
//             "Sample ID",
//             "sample_id"
//         ]);
//     }

//     // Lab Code: All client types
//     fixed_cols.push([
//         "Lab Code",
//         "lab_code"
//     ]);

//     // Reference Name: Farmer and Consultancy only
//     if (
//         ["farmer", "consultancy"].includes(client_type)
//     ) {
//         fixed_cols.push([
//             "Reference Name",
//             "reference_name"
//         ]);
//     }

//     // Lat, Long and Depth: All client types
//     fixed_cols.push([
//         "Lat",
//         "latitude"
//     ]);

//     fixed_cols.push([
//         "Long",
//         "longitude"
//     ]);

//     fixed_cols.push([
//         "Depth",
//         "depth"
//     ]);

//     const fixed_labels = [
//         "Sample ID",
//         "Lab Code",
//         "Reference Name",
//         "Lat",
//         "Long",
//         "Depth"
//     ];

//     // Test columns from HTML table headers
//     const test_headers = [];

//     frm.fields_dict.html.$wrapper
//         .find("thead th")
//         .each(function () {

//             const text = $(this).text().trim();

//             if (
//                 text &&
//                 !fixed_labels.includes(text)
//             ) {
//                 test_headers.push(text);
//             }
//         });

//     const headers = [
//         ...fixed_cols.map(c => c[0]),
//         ...test_headers
//     ];

//     const data = [headers];

//     (frm.doc.sample_data || []).forEach(row => {

//         const row_data = fixed_cols.map(
//             c => row[c[1]] ?? ""
//         );

//         // Test values are left empty
//         test_headers.forEach(() => {
//             row_data.push("");
//         });

//         data.push(row_data);
//     });

//     const ws = XLSX.utils.aoa_to_sheet(data);

//     const wb = XLSX.utils.book_new();

//     XLSX.utils.book_append_sheet(
//         wb,
//         ws,
//         "Sample Data"
//     );

//     XLSX.writeFile(
//         wb,
//         `${frm.doc.name}_Template.xlsx`
//     );

//     frappe.show_alert({
//         message: __("Template downloaded successfully"),
//         indicator: "green"
//     }, 5);
// }


// // =========================
// // CREATE SOIL TEST RESULT
// // =========================
// async function create_test_result(frm) {

//     await frappe.model.with_doctype(
//         "Soil Test Result"
//     );

//     let new_doc =
//         frappe.model.get_new_doc(
//             "Soil Test Result"
//         );

//     // Existing create_test_result code
//     // Continue your current implementation here
// }


// // =========================
// // LIST VIEW SETTINGS
// // =========================
// frappe.listview_settings[
//     "Soil Sample Collection"
// ] = {

//     onload(listview) {

//         listview.filter_area.add([
//             [
//                 "Soil Sample Collection",
//                 "is_generated_sample",
//                 "=",
//                 1
//             ]
//         ]);

//         setTimeout(function () {
//             $('[data-label="New"]').hide();
//         }, 300);

//     }
// };


// // =========================
// // GENERATED SAMPLE SETTINGS
// // =========================
// frappe.ui.form.on(
//     "Soil Sample Collection",
//     {

//         onload_post_render: function(frm) {

//             // Generated variant loaded from database
//             if (
//                 frm.doc.is_generated_sample &&
//                 !frm.is_new()
//             ) {

//                 // Force Frappe dirty flag to false
//                 frm.doc.__unsaved = 0;

//                 // Clear changed fields tracking list
//                 frm.clear_custom_buttons();

//                 // Update page indicators
//                 frm.dirty(false);

//                 frm.page.clear_indicator();

//                 if (frm.doc.workflow_state) {
//                     frm.page.set_indicator(
//                         frm.doc.workflow_state,
//                         "blue"
//                     );
//                 } else {
//                     frm.page.set_indicator(
//                         "Saved",
//                         "green"
//                     );
//                 }
//             }
//         },

//         refresh: function(frm) {

//             if (
//                 frm.doc.is_generated_sample &&
//                 !frm.is_new()
//             ) {

//                 // Prevent dynamic form field script triggers
//                 // from marking the form unsaved
//                 setTimeout(function() {

//                     if (frm.doc.__unsaved) {
//                         frm.doc.__unsaved = 0;
//                         frm.dirty(false);
//                     }

//                 }, 300);
//             }
//         }
//     }
// );




























// =========================
// FORM EVENTS
// =========================
frappe.ui.form.on("Soil Sample Collection", {
    refresh(frm) {

        // Top-center alert CSS
        if (!$("#top-center-alert-style").length) {
            $("head").append(`
                <style id="top-center-alert-style">
                    .alert-container {
                        top: 70px !important;
                        left: 50% !important;
                        right: auto !important;
                        bottom: auto !important;
                        transform: translateX(-50%) !important;
                    }
                </style>
            `);
        }

        console.log("Backend JS loaded");

        // Remove default Save button
        frm.page.clear_primary_action();

        // ── GROUP 1: Download Template  |  STANDALONE: Import Template Data ──
        if (
            !frm.is_new() &&
            frm.doc.sample_data &&
            frm.doc.sample_data.length > 0
        ) {

            // Show Download Template only for Soil Intaker L2
            if (frappe.user.has_role("Soil Intaker L1")) {
                frm.add_custom_button(
                    __("Download Template"),
                    function () {

                        // Check Save Table Data
                        if (cint(frm.doc.table_data_saved) !== 1) {

                            frappe.msgprint({
                                title: __("Save Table Data Required"),
                                indicator: "orange",
                                message: __(
                                    "You need to click Save Table Data before downloading the template."
                                )
                            });

                            return;
                        }

                        // Download regardless of status
                        export_template(frm);
                    },
                    __("Download")
                );
            }

            // Import Template Data (standalone button, no group)
            frm.add_custom_button(
                __("Import Template Data"),
                function () {
                    import_template(frm);
                }
            );
        }

        frm.page.clear_primary_action();

        // Hide Print icon and three-dot menu for everyone except Administrator
        if (frappe.session.user !== "Administrator") {
            frm.page.menu_btn_group.hide();

            frm.page.icon_group
                .find('use[href="#icon-printer"]')
                .closest("button")
                .hide();
        }

        // Arrange toolbar: Download -> Table Formation -> Import Template Data
        // (buttons come from several scripts, so we order them after all have loaded)
        setTimeout(function () {
            reorder_toolbar_buttons(frm);
        }, 600);

        // ── Move to Test Button ───────────────────────────────────
        if (false) {
            frm.add_custom_button(
                __("Move to Test"),
                () => {

                    console.log(
                        "Move to Test clicked"
                    );

                    // Validation
                    if (
                        ["Department", "Consultancy"]
                            .includes(
                                frm.doc.client_type
                            ) &&
                        frm.doc.is_master_sample
                    ) {

                        frappe.msgprint({
                            title:
                                __("Selection Not Allowed"),
                            indicator:
                                "orange",
                            message:
                                __(
                                    "Only generated samples can be moved to test for Department and Consultancy clients."
                                )
                        });

                        return;
                    }

                    // Status guard
                    if (
                        frm.doc.status !==
                        "With Research Assistant"
                    ) {

                        frappe.msgprint({
                            title:
                                __("Status Error"),
                            indicator:
                                "red",
                            message:
                                __(
                                    "Either not assigned/ Completed!"
                                )
                        });

                        return;
                    }

                    // Duplicate check
                    frappe.call({
                        method:
                            "frappe.client.get_list",

                        args: {
                            doctype:
                                "Soil Test Result",

                            filters: {
                                main_sample_id:
                                    frm.doc.name
                            },

                            fields: ["name"],
                            limit_page_length: 1
                        },

                        callback: function (r) {

                            console.log(
                                "API Response:",
                                r
                            );

                            if (
                                r &&
                                r.message &&
                                r.message.length > 0
                            ) {

                                let existing_name =
                                    r.message[0].name;

                                frappe.confirm(
                                    `Soil Test Result already exists (${existing_name})<br><br>Open existing record?`,

                                    function () {
                                        frappe.set_route(
                                            "Form",
                                            "Soil Test Result",
                                            existing_name
                                        );
                                    },

                                    function () {}
                                );

                            } else {

                                create_test_result(
                                    frm
                                );

                            }
                        },

                        error: function () {

                            create_test_result(
                                frm
                            );

                        }
                    });

                }
            ).addClass("btn-primary");
        }
    }
});


// =========================
// TOOLBAR ORDER HELPER
// Order: Download, Table Formation, Import Template Data
// Safe: wrapped in try/catch, so it can never break the form.
// =========================
function reorder_toolbar_buttons(frm) {
    try {
        const order = [
            __("Download"),
            __("Table Formation"),
            __("Import Template Data")
        ];

        const $bar = frm.page.inner_toolbar;
        if (!$bar || !$bar.length) return;

        const found = {};

        $bar.children().each(function () {
            const $el = $(this);
            const $btn = $el.is("button")
                ? $el
                : $el.children("button").first();

            const label = ($btn.text() || "").trim();

            if (order.includes(label)) {
                found[label] = $el;
            }
        });

        order.slice().reverse().forEach(function (label) {
            if (found[label]) {
                $bar.prepend(found[label]);
            }
        });

    } catch (e) {
        console.warn("Toolbar reorder skipped:", e);
    }
}


// =========================
// IMPORT TEMPLATE
// =========================
async function import_template(frm) {

    await frappe.require(
        "/assets/slis_app/js/xlsx.full.min.js"
    );

    let input =
        $('<input type="file" accept=".xlsx,.xls">');

    input.on(
        "change",
        function (e) {

            let file =
                e.target.files[0];

            if (!file)
                return;

            let reader =
                new FileReader();

            reader.onload =
                function (evt) {

                    let workbook =
                        XLSX.read(
                            evt.target.result,
                            {
                                type: "binary"
                            }
                        );

                    let sheet =
                        workbook.Sheets[
                            workbook.SheetNames[0]
                        ];

                    let rows =
                        XLSX.utils
                            .sheet_to_json(
                                sheet,
                                {
                                    defval: ""
                                }
                            );

                    fill_table_from_excel(
                        frm,
                        rows
                    );
                };

            reader.readAsBinaryString(
                file
            );
        }
    );

    input.click();
}


function fill_table_from_excel(frm, rows) {

    const { headers, $rows } = get_table(frm);
    const id_col = headers.indexOf("Sample ID");
    const code_col = headers.indexOf("Lab Code");
    let imported = 0;

    rows.forEach((excel_row, i) => {

        const sample_id = String(excel_row["Sample ID"] ?? "").trim();
        const lab_code = String(excel_row["Lab Code"] ?? "").trim();

        // Match by Sample ID (unique, even for profile samples)
        let $tr;
        if (sample_id && id_col >= 0) {
            $tr = $rows.filter(function () {
                return get_cell_value($(this), id_col) === sample_id;
            });
        } else {
            // No Sample ID (Consultancy): same row position, Lab Code must agree
            $tr = $rows.eq(i);
            if (lab_code && get_cell_value($tr, code_col) !== lab_code) return;
        }

        if (!$tr.length) return;
        imported++;

        // Fill every editable cell whose column is in the Excel file
        headers.forEach((header, col) => {
            const value = excel_row[header];
            if (value === undefined || String(value).trim() === "") return;

            $tr.children("td")
                .eq(col)
                .find("input:not([type=checkbox]), select, textarea")
                .first()
                .val(String(value).trim())
                .trigger("input")
                .trigger("change");
        });
    });

    frappe.show_alert({
        message: __("{0} of {1} rows imported. Click Save Table Data.", [imported, rows.length]),
        indicator: imported && imported === rows.length ? "green" : "orange"
    });
}


// =========================
// READ THE TABLE ON SCREEN
// =========================
function get_table(frm) {
    const $table = frm.fields_dict.html.$wrapper.find("table").first();
    return {
        headers: $table.find("thead th").map(function () {
            return $(this).text().trim();
        }).get(),
        $rows: $table.find("tbody tr")
    };
}

function get_cell_value($tr, col) {
    if (col < 0) return "";
    const $td = $tr.children("td").eq(col);
    const $field = $td.find("input:not([type=checkbox]), select, textarea").first();
    return String(($field.length ? $field.val() : $td.text()) ?? "").trim();
}


// =========================
// DOWNLOAD TEMPLATE
// (same columns, same order as the table on screen)
// =========================
async function export_template(frm) {
    await frappe.require("/assets/slis_app/js/xlsx.full.min.js");

    const { headers, $rows } = get_table(frm);

    if (!headers.length || !$rows.length) {
        frappe.msgprint(__("The sample table is not loaded yet."));
        return;
    }

    frappe.show_alert({ message: __("Preparing template download..."), indicator: "blue" });

    const is_consultancy =
        (frm.doc.client_type || "").toLowerCase().trim() === "consultancy";

    // Columns kept with their values. All others are tests and stay empty.
    const prefill = [
        "Sample ID", "Depth(in cm)", "Depth", "Latitude",
        "Longitude", "Reference Name", "Lab Code"
    ];

    // Consultancy templates have no Sample ID (as before)
    const columns = headers
        .map((label, index) => ({ label, index }))
        .filter(c => c.label && !(is_consultancy && c.label === "Sample ID"));

    const data = [columns.map(c => c.label)];

    $rows.each(function () {
        const $tr = $(this);
        data.push(columns.map(c =>
            prefill.includes(c.label) ? get_cell_value($tr, c.index) : ""
        ));
    });

    const ws = XLSX.utils.aoa_to_sheet(data);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, "Sample Data");
    XLSX.writeFile(wb, `${frm.doc.name}_Template.xlsx`);

    frappe.show_alert({ message: __("Template downloaded successfully"), indicator: "green" }, 5);
}


// =========================
// CREATE SOIL TEST RESULT
// =========================
async function create_test_result(frm) {

    await frappe.model.with_doctype(
        "Soil Test Result"
    );

    let new_doc =
        frappe.model.get_new_doc(
            "Soil Test Result"
        );

    // Existing create_test_result code
    // ivide ningalude current code
    // exact aayi continue cheyyuka
}


// =========================
// LIST VIEW SETTINGS
// =========================
frappe.listview_settings[
    "Soil Sample Collection"
] = {

    onload(listview) {

        listview.filter_area.add([
            [
                "Soil Sample Collection",
                "is_generated_sample",
                "=",
                1
            ]
        ]);

        setTimeout(function () {
            $('[data-label="New"]').hide();
        }, 300);

    }
};


// =========================
// GENERATED SAMPLE SETTINGS
// =========================
frappe.ui.form.on('Soil Sample Collection', {

    onload_post_render: function(frm) {

        // If this is a generated variant loaded from database
        if (frm.doc.is_generated_sample && !frm.is_new()) {

            // 1. Force Frappe dirty flag to false
            frm.doc.__unsaved = 0;

            // 2. Clear changed fields tracking list
            frm.clear_custom_buttons();

            // 3. Update page indicators to Saved state
            frm.dirty(false);

            frm.page.clear_indicator();

            if (frm.doc.workflow_state) {
                frm.page.set_indicator(frm.doc.workflow_state, 'blue');
            } else {
                frm.page.set_indicator('Saved', 'green');
            }
        }
    },

    refresh: function(frm) {

        if (frm.doc.is_generated_sample && !frm.is_new()) {

            // Prevent dynamic form field script triggers from marking unsaved
            setTimeout(function() {

                if (frm.doc.__unsaved) {
                    frm.doc.__unsaved = 0;
                    frm.dirty(false);
                }

            }, 300);
        }
    }
});