// Copyright (c) 2023, Abbey and contributors
// For license information, please see license.txt

frappe.ui.form.on('Loan Portfolio Transfer', {
	refresh: function(frm) {

	},
    portfolio_from: function (frm){
		if(frm.loans_editor){
			frm.loans_editor.hide_editor()
		}

        var loans_area = $("<div>").appendTo(frm.fields_dict.from_html.wrapper);

		let selected_attributes = {}

		if(!frm.loans_editor){

            frm.loans_editor = new frappe.LoanEditor(frm, loans_area, frm.doc.portfolio_from, selected_attributes)
        }
        else
        {
            frm.loans_editor.show();
        }
	}
});
