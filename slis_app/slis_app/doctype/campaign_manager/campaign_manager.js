
frappe.ui.form.on("Campaign Manager", {
    setup(frm) {
        frm.set_query("panchayath", function () {
            return {
                filters: {
                    district: frm.doc.district || ""
                }
            };
        });
    },

    refresh(frm) {
        render_campaign_gallery(frm);
    },

    district(frm) {
        frm.set_value("panchayath", "");
        render_campaign_gallery(frm);
    },

    campaign_images_add(frm) {
        render_campaign_gallery(frm);
    },

    campaign_images_remove(frm) {
        render_campaign_gallery(frm);
    }
});

frappe.ui.form.on("Campaign Image", {
    image(frm) {
        render_campaign_gallery(frm);
    },

    caption(frm) {
        render_campaign_gallery(frm);
    }
});

function render_campaign_gallery(frm) {
    const field = frm.fields_dict.gallery_html;

    if (!field || !field.$wrapper) return;

    const wrapper = field.$wrapper;
    const rows = frm.doc.campaign_images || [];

    wrapper.empty();

    if (!document.getElementById("stc-gallery-styles")) {
        const style = document.createElement("style");
        style.id = "stc-gallery-styles";
        style.textContent = `
            .stc-gallery {
                display: grid;
                grid-template-columns:
                    repeat(auto-fill, minmax(150px, 1fr));
                gap: 14px;
                margin-top: 12px;
            }

            .stc-gallery-card {
                overflow: hidden;
                border: 1px solid var(--border-color);
                border-radius: 10px;
                background: var(--card-bg);
            }

            .stc-gallery-item {
                display: block;
                width: 100%;
                height: 140px;
                padding: 0;
                border: 0;
                cursor: zoom-in;
                background: var(--subtle-fg);
            }

            .stc-gallery-item img {
                width: 100%;
                height: 100%;
                object-fit: cover;
                display: block;
            }

            .stc-gallery-caption {
                padding: 8px 10px;
                overflow-wrap: anywhere;
                font-size: 12px;
            }

            .stc-gallery-empty {
                padding: 20px;
                border: 1px dashed var(--border-color);
                border-radius: 8px;
                color: var(--text-muted);
                text-align: center;
            }

            .stc-gallery-preview {
                max-width: 100%;
                max-height: 70vh;
                display: block;
                margin: auto;
                object-fit: contain;
            }
        `;
        document.head.appendChild(style);
    }

    const imageRows = rows.filter(row => row.image);

    if (!imageRows.length) {
        wrapper.html(`
            <div class="stc-gallery-empty">
                No campaign images uploaded yet.
                Add images in the Campaign Images table above.
            </div>
        `);
        return;
    }

    const gallery = $('<div class="stc-gallery"></div>');

    imageRows.forEach(row => {
        const caption = row.caption || "Campaign image";

        const card = $(`
            <div class="stc-gallery-card">
                <button type="button"
                    class="stc-gallery-item"
                    aria-label="View campaign image">
                    <img loading="lazy" alt="">
                </button>
                <div class="stc-gallery-caption"></div>
            </div>
        `);

        card.find("img")
            .attr("src", row.image)
            .attr("alt", caption);

        card.find(".stc-gallery-item")
            .attr("data-image-url", row.image);

        card.find(".stc-gallery-caption").text(row.caption || "");

        gallery.append(card);
    });

    wrapper.append(gallery);

    wrapper.off("click.stcGallery", ".stc-gallery-item");

    wrapper.on(
        "click.stcGallery",
        ".stc-gallery-item",
        function () {
            const url = $(this).attr("data-image-url");
            const caption = $(this)
                .closest(".stc-gallery-card")
                .find(".stc-gallery-caption")
                .text();

            const dialog = new frappe.ui.Dialog({
                title: caption || __("Campaign Image"),
                size: "extra-large",
                fields: [
                    {
                        fieldtype: "HTML",
                        fieldname: "image_preview"
                    }
                ]
            });

            const preview = dialog.fields_dict.image_preview.$wrapper;
            const image = $("<img>")
                .addClass("stc-gallery-preview")
                .attr("src", url)
                .attr("alt", caption || "Campaign image");

            preview.empty().append(image);
            dialog.show();
        }
    );
}
