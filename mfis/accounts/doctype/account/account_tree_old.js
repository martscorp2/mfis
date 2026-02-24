frappe.provide("frappe.treeview_settings")

frappe.treeview_settings["Account"] = {
    breadcrumb: "Accounts",
	title: __("Chart of Accounts"),
	get_tree_root: false,
    filters: [
        {
            fieldname: 'branch',
            fieldtype:'Link',
            options: 'Branch',
            label: 'Branch',
            on_change: function() {
				var me = frappe.treeview_settings['Account'].treeview;
				var branch = me.page.fields_dict.branch.get_value();
				if (!branch) {
					frappe.throw(__("Please set a branch"));
				}
				frappe.call({
					method: "mfis.accounts.doctype.account.account.get_root_branch",
					args: {
						branch: branch,
					},
					callback: function(r) {
						console.log(r.message)
						if(r.message) {
							let root_branch = r.message.length ? r.message[0] : "";
							me.page.fields_dict.root_branch.set_value(root_branch);

							frappe.db.get_value("Branch", {"name": branch}, "allow_account_creation_against_child_branch", (r) => {
								frappe.flags.ignore_root_branch_validation = r.allow_account_creation_against_child_branch;
							});
						}
					}
				});
			}
        }
    ],
	root_label: "Accounts",
	get_tree_nodes: 'mfis.accounts.utils.get_children',
	on_get_node: function(nodes, deep=false) {
		if (frappe.boot.user.can_read.indexOf("GL Entry") == -1) return;

		let accounts = [];
		if (deep) {
			// in case of `get_all_nodes`
			accounts = nodes.reduce((acc, node) => [...acc, ...node.data], []);
		} else {
			accounts = nodes;
		}

		const get_balances = frappe.call({
			method: 'mfis.accounts.utils.get_account_balances',
			args: {
				accounts: accounts,
				branch: cur_tree.args.branch
			},
		});

		get_balances.then(r => {
			if (!r.message || r.message.length == 0) return;

			for (let account of r.message) {

				const node = cur_tree.nodes && cur_tree.nodes[account.value];
				if (!node || node.is_root) continue;

				// show Dr if positive since balance is calculated as debit - credit else show Cr
				const balance = account.balance_in_account_currency || account.balance;
				const dr_or_cr = balance > 0 ? "Dr": "Cr";
				const format = (value, currency) => format_currency(Math.abs(value), currency);

				if (account.balance!==undefined) {
					node.parent && node.parent.find('.balance-area').remove();
					$('<span class="balance-area pull-right">'
						+ (account.balance_in_account_currency ?
							(format(account.balance_in_account_currency, account.account_currency) + " / ") : "")
						+ format(account.balance, account.company_currency)
						+ " " + dr_or_cr
						+ '</span>').insertBefore(node.$ul);
				}
			}
		});
	},
	add_tree_node: 'mfis.accounts.utils.add_ac',
	menu_items:[
		{
			label: __('New Branch'),
			action: function() { frappe.new_doc("Branch", true) },
			condition: 'frappe.boot.user.can_create.indexOf("Branch") !== -1'
		}
	],
	fields: [
		{fieldtype:'Data', fieldname:'account_name', label:__('New Account Name'), reqd:true,
			description: __("Name of new Account. Note: Please don't create accounts for Customers and Suppliers")},
		{fieldtype:'Data', fieldname:'account_number', label:__('Account Number'),
			description: __("Number of new Account, it will be included in the account name as a prefix")},
		{fieldtype:'Check', fieldname:'is_group', label:__('Is Group'),
			description: __('Further accounts can be made under Groups, but entries can be made against non-Groups')},
		{fieldtype:'Select', fieldname:'root_type', label:__('Root Type'),
			options: ['Asset', 'Liability', 'Equity', 'Income', 'Expense'].join('\n'),
			depends_on: 'eval:doc.is_group && !doc.parent_account'},
		{fieldtype:'Select', fieldname:'account_type', label:__('Account Type'),
			options: frappe.get_meta("Account").fields.filter(d => d.fieldname=='account_type')[0].options,
			description: __("Optional. This setting will be used to filter in various transactions.")
		},
		{fieldtype:'Float', fieldname:'tax_rate', label:__('Tax Rate'),
			depends_on: 'eval:doc.is_group==0&&doc.account_type=="Tax"'},
		{fieldtype:'Link', fieldname:'account_currency', label:__('Currency'), options:"Currency",
			description: __("Optional. Sets company's default currency, if not specified.")}
	],
	ignore_fields:["parent_account"],
	onload: function(treeview) {
		frappe.treeview_settings['Account'].treeview = {};
		$.extend(frappe.treeview_settings['Account'].treeview, treeview);
		function get_branch() {
			return treeview.page.fields_dict.branch.get_value();
		}

		// tools
		treeview.page.add_inner_button(__("Chart of Cost Centers"), function() {
			frappe.set_route('Tree', 'Cost Center', {company: get_branch()});
		}, __('View'));

		// treeview.page.add_inner_button(__("Period Closing Voucher"), function() {
		// 	frappe.set_route('List', 'Period Closing Voucher', {company: get_branch()});
		// }, __('View'));


		treeview.page.add_inner_button(__("Journal Entry"), function() {
			frappe.new_doc('Journal Entry', {company: get_branch()});
		}, __('Create'));
		treeview.page.add_inner_button(__("Branch"), function() {
			frappe.new_doc('Branch');
		}, __('Create'));

		// financial statements
		for (let report of ['Trial Balance', 'General Ledger', 'Balance Sheet',
			'Profit and Loss Statement', 'Cash Flow Statement', 'Accounts Payable', 'Accounts Receivable']) {
			treeview.page.add_inner_button(__(report), function() {
				frappe.set_route('query-report', report, {company: get_branch()});
			}, __('Financial Statements'));
		}

	},
	toolbar: [
		{
			label:__("Add Child"),
			condition: function(node) {
				return frappe.boot.user.can_create.indexOf("Account") !== -1
					&& (!frappe.treeview_settings['Account'].treeview.page.fields_dict.branch.get_value()
					|| frappe.flags.ignore_root_branch_validation)
					&& node.expandable && !node.hide_add;
			},
			click: function() {
				var me = frappe.views.trees['Account'];
				me.new_node();
			},
			btnClass: "hidden-xs"
		},
		{
			condition: function(node) {
				return !node.root && frappe.boot.user.can_read.indexOf("GL Entry") !== -1
			},
			label: __("View Ledger"),
			click: function(node, btn) {
				frappe.route_options = {
					"account": node.label,
					"from_date": frappe.sys_defaults.year_start_date,
					"to_date": frappe.sys_defaults.year_end_date,
					"branch": frappe.treeview_settings['Account'].treeview.page.fields_dict.branch.get_value()
				};
				frappe.set_route("query-report", "General Ledger");
			},
			btnClass: "hidden-xs"
		}
	],
	extend_toolbar: true
}