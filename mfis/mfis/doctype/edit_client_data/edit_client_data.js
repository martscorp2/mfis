// Copyright (c) 2025, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Edit Client Data', {
	
			client: function(frm) {
				if (frm.doc.client) {
					frappe.db.get_doc('Client', frm.doc.client)
						.then(client => {
							frm.set_value('contact', client.mobile);
							frm.set_value('first_name', client.first_name);
							frm.set_value('middle_name', client.middle_name);
							frm.set_value('last_name', client.last_name);
							frm.set_value('full_name', client.full_name);
							frm.set_value('gender', client.gender);
							frm.set_value('district', client.district2);
							frm.set_value('division', client.divisions2);
							frm.set_value('sub_county', client.subcounty2);
							frm.set_value('parish', client.parish2);
							frm.set_value('village', client.village2);
					
							frm.set_value('identifiers', client.identifiers);
						});
				}
			},  first_name: function(frm) {
				update_full_name(frm);
			},
			middle_name: function(frm) {
				update_full_name(frm);
			},
			last_name: function(frm) {
				update_full_name(frm);
			}
	
		
	
});

function update_full_name(frm) {
    let parts = [];
    if (frm.doc.first_name) parts.push(frm.doc.first_name);
    if (frm.doc.middle_name) parts.push(frm.doc.middle_name);
    if (frm.doc.last_name) parts.push(frm.doc.last_name);

    frm.set_value('full_name', parts.join(" "));
}
