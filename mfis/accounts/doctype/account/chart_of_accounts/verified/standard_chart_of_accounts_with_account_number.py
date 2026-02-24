from frappe import _


def get():
	return {
		_("Assets"): {
			_("Current Assets"): {
				"account_number": "110000-160000",
			},
			_("Fixed Assets"): {
				"account_number": "170000",
			},
			_("Investments"): {"is_group": 1, "account_number": "180000"},
			_("Temporary Accounts"): {
				_("Temporary Opening"): {"account_type": "Temporary", "account_number": "191000"},
				"account_number": "190000",
			},
			"root_type": "Asset",
			"account_number": "100000",
		},
		_("Expenses"): {
			_("Direct Expenses"): {
				"account_number": "510000",
			},
			_("Indirect Expenses"): {
				"account_number": "520000",
			},
			"root_type": "Expense",
			"account_number": "500000",
		},
		_("Income"): {
			_("Direct Income"): {
				"account_number": "410000",
			},
			_("Indirect Income"): {"is_group": 1, "account_number": "420000"},
			"root_type": "Income",
			"account_number": "400000",
		},
		_("Liabilities"): {
			_("Current Liabilities"): {
				_("Accounts Payable"): {
					_("Creditors"): {"account_type": "Payable", "account_number": "211000"},
					"account_number": "210000",
				},
				"account_number": "210000-240000",
			},
			"root_type": "Liability",
			"account_number": "200000",
		},
		_("Equity"): {
			_("Capital Stock"): {"account_type": "Equity", "account_number": "310000"},
			_("Dividends Paid"): {"account_type": "Equity", "account_number": "320000"},
			_("Opening Balance Equity"): {"account_type": "Equity", "account_number": "330000"},
			_("Retained Earnings"): {"account_type": "Equity", "account_number": "340000"},
			"root_type": "Equity",
			"account_number": "300000",
		},
	}
