
frappe.ui.form.on('Banking Account', {
    refresh: function(frm) {
           frm.events.add_custom_buttons(frm);
       
    },
    onload: function(frm) {
        frm.events.autopopulate_child_table(frm);
     
    },
    autopopulate_child_table: function(frm) {
        var url_today = window.location.origin + '/api/method/mfis.clients.get_cash_account_balance_today';
        var url_monthly = window.location.origin + '/api/method/mfis.clients.get_cash_account_balance_monthly';
        var url_annual = window.location.origin + '/api/method/mfis.clients.get_cash_account_balance_annual';
        var url_denominations = window.location.origin + '/api/method/mfis.clients.get_total_50note';

        var query_params = '?keyword=' + encodeURIComponent(frm.doc.name);

        var full_url_today = url_today + query_params;
        var full_url_monthly = url_monthly + query_params;
        var full_url_annual = url_annual + query_params;
        var full_url_denominations = url_denominations + query_params;

        // Fetch data for today
        $.ajax({
            url: full_url_today,
            type: 'GET',
            dataType: 'json',
            success: function(response) {
                if (response && response.message) {
                    var cashAccountBalance = response.message;
                    frm.set_value('balancecarried', cashAccountBalance);
                } else {
                    console.error('Empty response data for today.');
                }
            },
            error: function(xhr, status, error) {
                console.error('Error fetching data for today:', error);
            }
        });

        // Fetch data for monthly balance
        $.ajax({
            url: full_url_monthly,
            type: 'GET',
            dataType: 'json',
            success: function(response) {
                if (response && response.message) {
                    var cashAccountBalance = response.message;
                    frm.set_value('balance_carried_monthly', cashAccountBalance);
                } else {
                    console.error('Empty response data for monthly balance.');
                }
            },
            error: function(xhr, status, error) {
                console.error('Error fetching data for monthly balance:', error);
            }
        });

        // Fetch data for annual balance
        $.ajax({
            url: full_url_annual,
            type: 'GET',
            dataType: 'json',
            success: function(response) {
                if (response && response.message) {
                    var cashAccountBalance = response.message;
                    frm.set_value('balance_carried_annually', cashAccountBalance);
                } else {
                    console.error('Empty response data for annual balance.');
                }
            },
            error: function(xhr, status, error) {
                console.error('Error fetching data for annual balance:', error);
            }
        });

        // Fetch denominations data
        $.ajax({
            url: full_url_denominations,
            type: 'GET',
            dataType: 'json',
            success: function(response) {
                if (response && response.message) {
                    var denominations_data = response.message;
                    if (denominations_data) {
                        // Extract keys and sort them in descending order
                        var sorted_keys = Object.keys(denominations_data).sort(function(a, b) {
                            return b - a;
                        });
                        // Clear existing rows
                        frm.clear_table('denominations');
                        // Loop through the sorted keys and populate the table
                        sorted_keys.forEach(function(denomination) {
                            var row = frappe.model.add_child(frm.doc, 'denominations');
                            row.note = denomination;
                            row.qty = denominations_data[denomination];
                            row.total = denomination * denominations_data[denomination];
                        });
                        // Refresh the form
                        frm.refresh_field('denominations');
                    }
                } else {
                    console.error('Empty response data for denominations.');
                }
            },
            error: function(xhr, status, error) {
                console.error('Error fetching data for denominations:', error);
            }
        });
    },
    add_custom_buttons: function(frm) {
        // Add custom buttons
        frm.add_custom_button(__('Statement'), function() {
            frappe.route_options = {
                "branch": frm.doc.branch,
                "account": frm.doc.name
            };
            frappe.set_route("query-report", "Banking Account Statement");
        }, __('View Statement'));

        frm.add_custom_button(__('Float Certificate'), function() {
            frappe.route_options = {
                "branch": frm.doc.branch,
                "account": frm.doc.name
            };
            frappe.set_route("query-report", "Float certificate");
        }, __('View Float Certificate'));
    }
});
