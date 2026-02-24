// Copyright (c) 2024, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Group Account Members', {
	refresh: function(frm) {
		frm.cscript.client = function(doc) {
		

		                       
 $.ajax({
	url: `${window.location.origin}/api/method/mfis.clients.change_officer3?staff_id=${frm.doc.cltype}&account=${frm.doc.client}`,
	type: 'GET',
	dataType: 'json',
	success: function(response) {
		var data = response.message;
		frm.set_value("client_name", data);
	},
	error: function(xhr, status, error) {
		console.error('Error fetching data:', error);
	}
});


		

        }
	}
});
