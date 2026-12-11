frappe.listview_settings['Soil Sample Collection'] = {
    onload: function(listview) {
        listview.page.add_inner_button(__('Generate Transfer Cover Letter'), function() {
            let selected_docs = listview.get_checked_items();

            if (selected_docs.length === 0) {
                frappe.msgprint(__('Please select at least one sample collection record.'));
                return;
            }

            // All selected records must share the same parent sample
            let first_ref_id = selected_docs[0].parent_sample;
            let invalid_ref = selected_docs.some(doc => doc.parent_sample !== first_ref_id);

            if (invalid_ref) {
                frappe.msgprint({
                    title: __('Selection Mismatch'),
                    indicator: 'orange',
                    message: __('All selected records must have the same <b>Parent Sample / Reference ID</b> so that required test parameters remain uniform.')
                });
                return;
            }

            let names = selected_docs.map(doc => doc.name);

            let print_url = frappe.urllib.get_full_url(
                "/api/method/slis_app.api.transfer_letter.download_transfer_letter?" +
                "name=" + encodeURIComponent(names[0]) +
                "&selected_names=" + encodeURIComponent(JSON.stringify(names)) +
                "&format=" + encodeURIComponent("transfer cover letterr")
            );

            window.open(print_url, '_blank');
        }, __('Actions'));
    }
};