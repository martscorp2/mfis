
// import DataTable from "frappe-datatable";
// window.DataTable = DataTable;
frappe.provide('mfis.loan_ledger_card');

frappe.pages['loan-ledger-card'].on_page_load = function(wrapper) {
	frappe.ui.make_app_page({
		parent: wrapper,
		title: __('Loan Ledger Card')
	});

	let loan_ledger_card = new LoanLedgerCard(wrapper);

	$(wrapper).bind('show', ()=> {
		loan_ledger_card.show();
	});

}

class LoanLedgerCard {
	constructor(wrapper) {
		this.wrapper = $(wrapper);
		this.page = wrapper.page;
		this.sidebar = this.wrapper.find('.layout-side-section');
		this.main_section = this.wrapper.find('.layout-main-section');
		this.start = 0;
	}

	show() {
		frappe.breadcrumbs.add('Loan');
		this.sidebar.remove();

		this.setup_filters()


	}

	make_loan_profile() {
		this.page.set_title(__('Loan Ledger Card'));
		this.show_loan_info();
	}

	setup_filters() {
		let me = this;

		this.main_section.empty().append(frappe.render_template('loan_ledger_card'));


		let loan = frappe.ui.form.make_control({
			parent: $('.doctype-filter'),
			df: {
				fieldtype: 'Link',
				options: 'Loan',
				fieldname: 'loan',
				label: "Select Loan",
				placeholder: __('Select Loan'),
				only_select: true,
				change: () => {
					me.loan_id = '';
					if (me.loan_id != loan.get_value() && loan.get_value()) {
						me.start = 0;
						me.loan_id = loan.get_value();
						me.make_loan_profile();
					}
				}
			}
		});
		loan.refresh();

		if (frappe.route_options && !this.loan_id) {
			loan.set_value(frappe.route_options.loan);
			this.patient_id = frappe.route_options.loan;
		}
	}

	show_loan_info() {
		this.get_loan_info().then(() => {
			$('.loan-details').empty().append(frappe.render_template('loan-details', {
				client_name: this.loan.client_name,
				loan_account: this.loan.name,
				account: this.loan.client_account,
				// principal: new Intl.NumberFormat('en-IN', {style: 'currency', currency: 'UGX'}).format(this.loan.principal),
				principal: frappe.format(this.loan.principal, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
				interest: frappe.format(this.loan.interest_disbursed, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
				disbursed_on: frappe.format(this.loan.expected_disbursement_date, { fieldtype: 'Date' }),
				principal_paid: frappe.format(this.loan.principal_repaid_derived, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
				interest_paid: frappe.format(this.loan.interest_repaid_derived, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
				principal_outstanding: frappe.format(this.loan.principal_outstanding_derived, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
				interest_outstanding: frappe.format(this.loan.interest_outstanding_derived, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
			}));
			this.show_loan_statement();
		});
	}

	get_loan_info() {
		return frappe.xcall('frappe.client.get', {
			doctype: 'Loan',
			name: this.loan_id,
		}).then((loan) => {
			if (loan) {
				this.loan = loan;
			}
		});
	}

	show_loan_statement() {
		let me = this;

		$('.loan-statement').empty()

		frappe.call({
			'method': 'mfis.loan.doctype.loan_repayment.repayment_statement.create',
			args: {
				loan: me.loan_id
			},
			freeze: true,
			freeze_message: "Fetching transactions..",
			callback: function(r) {
				let data = r.message;
				let details = ``;
				let cleaned_data = []

				data.forEach(row => {
					cleaned_data.push([
						frappe.format(row.posting_date, { fieldtype: 'Date' }),
						frappe.format(row.amount, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
						frappe.format(row.principal_repaid, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
						frappe.format(row.interest_repaid, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
						frappe.format(row.penalties_repaid, {fieldtype: 'Currency', options: 'currency'}, { inline: true }),
						frappe.format(row.principal_outstanding, {fieldtype: 'Currency', options: 'currency'}, { inline: true })
						])
				})
				const datatable = new DataTable($('.loan-statement')[0], {
					columns: [{name: 'Date', width: 200},
						{name: 'Loan Deposit', width: 150},
						{name: 'Principle', width: 150},
						{name: 'Interest', width: 120},
						{name: 'Penalty', width: 100},
						{name: 'Principle Balance', width: 150}],
					data: cleaned_data
				  });
			}
		});

	}
}