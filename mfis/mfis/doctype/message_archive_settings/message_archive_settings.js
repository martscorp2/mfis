// Copyright (c) 2025, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Message Archive Settings', {
	refresh: function(frm) {
    frm.add_custom_button(__('Resume On Pending Messages'), function () {

            frappe.show_progress('Processing', 10, 100, 'Starting...');

            frappe.call({
                method: "mfis.clients.process_pending_messages",
                freeze: true,
                freeze_message: "Processing messages...",
                callback: function (r) {
                    frappe.show_progress('Processing', 100, 100, 'Completed');

                    frappe.msgprint("✅ Messages processed successfully");
                },
                error: function () {
                    frappe.hide_progress();
                    frappe.msgprint("❌ Error while processing messages");
                }
            });

            // Fake progress animation while waiting
            let progress = 10;
            let interval = setInterval(() => {
                progress += 10;
                if (progress >= 90) {
                    clearInterval(interval);
                }
                frappe.show_progress('Processing', progress, 100, 'Working...');
            }, 1000);

        });
	}
});
