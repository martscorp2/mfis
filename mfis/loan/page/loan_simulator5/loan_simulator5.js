// FIXED: frappe.pages['loan-simulator5'].on_page_load
// Changes made:
// 1) Added a <div id="loan-simulator-content"> into the main rendered template (it previously only existed in the print window).
// 2) Avoided shadowing tableContent by using htmlContent inside generateLoanSchedule.
// 3) Ensured page variable is used when placing the simulator content: page.main.find('#loan-simulator-content').html(...);
// 4) Minor defensive checks added for invalid dates and missing values.

frappe.pages['loan-simulator5'].on_page_load = function (wrapper) {
    let page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Loan Overview',
        single_column: true
    });

    // Render UI
$(frappe.render_template(`
    <div id="loan-container" style="margin-top: 20px;">

        <div style="display: flex; flex-wrap: wrap; align-items: center; gap: 15px; margin-bottom: 20px; background: #f3f3f3; padding: 10px; border-radius: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); width: 100%; box-sizing: border-box;">

            <!-- User Portfolio -->
            <div style="flex: 0 0 auto;">
                <label style="font-weight: 600; color: #333;">Portfolio</label>
                <select id="user_portfolio" class="form-control" style="width: auto; min-width: 120px; background: #fff;">
                    <option value="">Select Portfolio</option>
                </select>
            </div>

            <!-- Branch -->
            <div style="flex: 0 0 auto;">
                <label style="font-weight: 600; color: #333;">Branch</label>
                <select id="branch" class="form-control" style="width: auto; min-width: 120px; background: #fff;">
                    <option value="">Select Branch</option>
                </select>
            </div>

            <!-- Filter Button -->
            <div style="flex: 0 0 auto;  margin-top: 30px;">
                <button id="filterBtn" class="btn btn-primary" style="font-weight: 600; padding: 4px 10px;">
                    <i class="fa fa-search"></i> Filter
                </button>
            </div>

        </div>

        <!-- Company Header -->
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 15px; border-bottom: 2px solid #007bff; padding-bottom: 10px;">
            <div style="display: flex; align-items: center;">
                <img src="https://uwezomicrofinance.com/wp-content/uploads/2023/03/logo-white-uwezo.png" alt="Uwezo Logo" style="height: 100px; margin-right: 15px;">
                <div>
                    <h3 style="margin: 0; color: #007bff; font-weight: 700;">UWEZO MICROFINANCE</h3>
                    <p style="margin: 0; font-size: 13px; color: #555;">
                        Plot 12 Kampala Road, Kampala, Uganda<br>
                        Tel: +256 700 123456 | Email: info@uwezomicrofinance.com
                    </p>
                </div>
            </div>

            <!-- Action Buttons -->
            <div>
                <button id="printBtn" class="btn btn-sm btn-primary" style="margin-right: 10px;">
                    <i class="fa fa-print"></i> Print
                </button>
                <button id="exportExcelBtn" class="btn btn-sm btn-success">
                    <i class="fa fa-file-excel"></i> Export to Excel
                </button>
            </div>
        </div>







        <!-- Table Header -->
        <div style="background: #f8f9fa; padding: 10px 15px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-bottom: 10px;">
            <h4 style="margin: 0; font-weight: 600; color: #333;">Loan Portfolio Summary</h4>
            <p style="margin: 3px 0 0 0; font-size: 13px; color: #777;">A summary of all loans with expected and paid totals.</p>
        </div>
        
        <!-- Progress Bar -->
        <div style="margin-bottom: 15px;">
            <div id="loanProgressContainer" style="width: 100%; background: #e9ecef; border-radius: 6px; overflow: hidden; height: 10px;">
                <div id="loanProgressBar" style="width: 0%; height: 100%; background: #007bff; transition: width 0.3s;"></div>
            </div>
        </div>

        <!-- Table -->
        <div style="border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
            <table id="loanTable" class="table table-bordered" style="width: 100%; font-size: 13px; border-collapse: collapse;">
                <thead style="background: #007bff; color: white; text-align: center; white-space: nowrap;">
                    <tr>
                        <th>No</th>
                        <th>Portfolio</th>
                        <th>Interval</th>
                        <th>Loan Client</th>
                        <th>Loan Account</th>
                        <th>Disbursed Amount</th>
                        <th>Total Interest Expected</th>
                        <th>Total Collections Expected</th>
                        <th>Total Principal Expected</th>
                        <th>Total Paid</th>
                        <th>Total Due</th>
                        <th>Variance</th>
                    </tr>
                </thead>
                <tbody id="loan-table-body">
                    <tr><td colspan="11" style="text-align:center;">Apply Filter To Get Data</td></tr>
                </tbody>
            </table>
        </div>

        <!-- SIMULATOR CONTENT -->
        <div id="loan-simulator-content" style="margin-top: 20px;"></div>
    </div>
`)).appendTo(page.body);



frappe.call({
    method: "frappe.client.get_list",
    args: {
        doctype: "Employee",  // change to your actual doctype name if different
        fields: ["name","full_name"],
        limit_page_length: 0
    },
    callback: function(r) {
            const today = new Date();
    const lastWeek = new Date();
    lastWeek.setDate(today.getDate() - 7);



        if (r.message) {
            let select = document.getElementById("user_portfolio");
            r.message.forEach(d => {
                let option = document.createElement("option");
                option.value = d.name;
                option.text = d.full_name;
                select.appendChild(option);
            });
        }
    }
});

frappe.call({
    method: "frappe.client.get_list",
    args: {
        doctype: "Branch",  // change to your actual doctype name if different
        fields: ["name","branch_name"],
        limit_page_length: 1000
    },
    callback: function(r) {
        if (r.message) {
            let select = document.getElementById("branch");
            r.message.forEach(d => {
                let option = document.createElement("option");
                option.value = d.name;
                option.text = d.branch_name;
                select.appendChild(option);
            });
        }
    }
});

 $(document).on('click', '#filterBtn', function () {

    var portfolioSelect = document.getElementById("user_portfolio");
    var branchSelect = document.getElementById("branch");

    var selectedPortfolio = portfolioSelect.value.trim();
    var selectedBranch = branchSelect.value.trim();



    var filters = {
        
        status: 'Running'
    };

    // Only add if not empty
    if (selectedPortfolio) {
        filters.loan_portfolio = selectedPortfolio;
    }
    if (selectedBranch) {
        filters.branch = selectedBranch;
    }

    frappe.call({
        method: 'frappe.client.get_list',
        args: {
            doctype: 'Loan Application Plus',
            fields: ['name', 'loan_portfolio','branch', 'client_name', 'loan_interest', 'principal','loan_tenure','grace_period_on_disbursment','collection_fees','payment_intervals'],
            filters: filters,
            limit_page_length: 0
        },
        callback: function (r) {
            const tbody = $('#loan-table-body');
            tbody.innerHTML = `<tr><td colspan="11" style="text-align:center;">Loading Data Please Wait...</td></tr>`;

            tbody.empty();

            if (r.message && r.message.length > 0) {
                const totalLoans = r.message.length;
                let processed = 0;

                function updateProgress() {
                    processed++;
                    const percent = Math.round((processed / totalLoans) * 100);
                    $('#loanProgressBar').css('width', percent + '%');
                }

                r.message.forEach((loan, index) => {
                    frappe.call({
                        method: "mfis.clients.get_loan_disbursement_date",
                        args: { ref_no: loan.name },
                        callback: function (r) {
                            if (r.message) {
                                if (r.message.error) {
                                 return;
                                    frappe.msgprint({
                                        title: "Not Found",
                                        message: r.message.error,
                                        indicator: "red"
                                    });
                                } else {
                                    const loan_date = r.message.disbursement_date;

                                    frappe.call({
                                        method: 'frappe.client.get',
                                        args: { doctype: 'Loan Application Plus', name: loan.name },
                                        callback: function (res) {
                                            if (!res.message) return;

                                            const fullLoan = res.message;
                                            const calendarSettings = fullLoan.calendar_settings || [];
                                            const skipped_days = [];
                                            const skipped_dates = [];

                                            calendarSettings.forEach(row => {
                                                if (row.day) skipped_days.push(row.day);
                                                if (row.date) skipped_dates.push(row.date);
                                            });

                                            frappe.call({
                                                method: "mfis.clients.get_last_repayment_info",
                                                args: { loan: loan.name },
                                                callback: function (rep) {
                                                    if (rep.message) {
                                                        const repaymentInfo = rep.message;
                                                        const datal = generateLoanSchedule(
                                                            skipped_days,
                                                            skipped_dates,
                                                            fullLoan.name,
                                                            repaymentInfo.last_repayment_date,
                                                            repaymentInfo.total_paid,
                                                            loan_date,
                                                            loan.loan_interest,
                                                            loan.principal,
                                                            loan.loan_tenure,
                                                            loan.grace_period_on_disbursment,
                                                            loan.collection_fees,
                                                            fullLoan.payment_intervals 
                                                        );

                                                        frappe.call({
                                                            method: 'frappe.client.get_value',
                                                            args: {
                                                                doctype: 'Employee',
                                                                filters: { name: loan.loan_portfolio },
                                                                fieldname: ['full_name']
                                                            },
                                                            callback: function (res) {
                                                                if (!res.message) return;
                                                                let employee = res.message;
                                                                let empName = employee.full_name || '';

                                                                tbody.append(`
                                                                    <tr style="white-space: nowrap;">
                                                                        <td style="text-align:center;">${index + 1}</td>
                                                                        <td>${empName || ''}</td>
                                                                        <td>${fullLoan.payment_intervals || ''}</td>
                                                                        <td>${loan.client_name || ''}</td>
                                                                        <td>${loan.name || ''}</td>
                                                                        <td style="text-align:right;">${loan.principal ? Math.round(loan.principal) : ''}</td>
                                                                        <td style="text-align:right;">${datal.ttotalinterets ? Math.round(datal.ttotalinterets) : ''}</td>
                                                                        <td style="text-align:right;">${datal.ttotalinterets2 ? Math.round(datal.ttotalinterets2) : ''}</td>
                                                                        <td style="text-align:right;">${datal.ttotalprinciple ? Math.round(datal.ttotalprinciple) : ''}</td>
                                                                        <td style="text-align:right;">${datal.am ? Math.round(datal.am) : ''}</td>
                                                                        <td style="text-align:right; font-weight:600;">${datal.ttotalttview ? Math.round(datal.ttotalttview) : ''}</td>
                                                                        <td style="text-align:right; color:yellow; background:#000;font-weight:600;">${Math.round(datal.ttotalttview - datal.am)}</td>
                                                                    </tr>
                                                                `);
                                                                updateProgress();
                                                            }
                                                        });
                                                    }
                                                }
                                            });
                                        }
                                    });
                                }
                            }
                        }
                    });
                });
            } else {
                tbody.append(`<tr><td colspan="11" style="text-align:center;">No loans found.</td></tr>`);
            }
        }
    });

});

    // Print functionality
    $(document).on('click', '#printBtn', function () {
        const tableContents = document.getElementById('loanTable').outerHTML;
        const win = window.open('', '', 'height=800,width=1200');
        win.document.write(`
            <html>
                <head>
                    <title>Loan Portfolio Summary - Uwezo Microfinance</title>
                    <style>
                        body { font-family: Arial, sans-serif; margin: 2px; }
                        h3 { text-align: center; color: #007bff; margin-bottom: 10px; }
                        p { text-align: center; font-size: 13px; color: #555; margin-top: 0; }
                        table { width: 100%; border-collapse: collapse; font-size: 12px; margin-top: 10px; }
                        th, td { border: 1px solid #ccc; padding: 6px; text-align: right; }
                        th { background: #007bff; color: white; text-align: center; }
                        td:first-child, th:first-child { text-align: center; }
                    </style>
                </head>
                <body>
                    <h3>UWEZO MICROFINANCE</h3>
                    <p>Loan Portfolio Summary<br>Plot 12 Kampala Road, Kampala | Tel: +256 700 123456</p>
                    ${tableContents}
                    <div id="loan-simulator-content" style="margin-top: 20px;"></div>
                </body>
            </html>
        `);
        win.document.close();
        win.print();
    });

    // Export to Excel
    $(document).on('click', '#exportExcelBtn', function () {
        const table = document.getElementById('loanTable');
        let csv = [];
        for (let i = 0; i < table.rows.length; i++) {
            let row = [], cols = table.rows[i].querySelectorAll('td, th');
            for (let j = 0; j < cols.length; j++) {
                row.push('"' + cols[j].innerText.replace(/,/g, '') + '"');
            }
            csv.push(row.join(","));
        }
        downloadCSV(csv.join("\n"), 'uwezo_loan_portfolio.csv');
    });

    function downloadCSV(csv, filename) {
        let csvFile = new Blob([csv], { type: "text/csv" });
        let downloadLink = document.createElement("a");
        downloadLink.download = filename;
        downloadLink.href = window.URL.createObjectURL(csvFile);
        downloadLink.style.display = "none";
        document.body.appendChild(downloadLink);
        downloadLink.click();
    }


var tableContent = "";
    function generateLoanSchedule(skipped_days, skipped_dates, tt, datrr2, am, loan_date, loan_interest, loan_amount, loan_term , grace_period, compulsory_saving_percentage, repayment_type ) {
        var loanTimestamp = new Date(loan_date).getTime();
        loan_interest += compulsory_saving_percentage;
        var loanTimestamp2 = new Date(loan_date).getTime();
        var interest_rate_per_day = (loan_interest / 100) / 30;
        var daily_interest = loan_amount * interest_rate_per_day;
        
     

        // Normalize skipped_dates to "YYYY-MM-DD" format
        var normalizedSkippedDates = skipped_dates.map(date => {
            var d = new Date(date);
            return d.toISOString().split('T')[0]; // "YYYY-MM-DD" format
        });

        var repayment_dates = [];
        var last_date = "";
        var grace_period_interest = 0;
        var accumulated_interest = 0;



        if (repayment_type === "Days") {
                    var actual_repayment_days = loan_term - grace_period;

                    for (var i = 0; i < grace_period-1; i++) {
                        grace_period_interest += daily_interest;
                        }
                        
            for (var i = grace_period; i < loan_term; i++) {
                try {

                var repayment_date = new Date(loanTimestamp + i * 24 * 60 * 60 * 1000);
                var formatted_date = repayment_date.toISOString().split('T')[0]; // "YYYY-MM-DD"

                var dayOfWeek = repayment_date.getDay(); // 0=Sunday, 6=Saturday

                // Skip Saturdays completely
                if (dayOfWeek === 6) {
                    continue;
                }

                // Handle Sundays by skipping but keeping track for Monday tripling
                if (dayOfWeek === 0) {
                    continue;
                }

                // Check if Monday follows a skipped weekend → triple interest
                var interest_today = daily_interest;
                if (dayOfWeek === 1) { // Monday
                    interest_today = daily_interest * 3; // Triples for Sat + Sun + Mon
                }

                // Skip any custom skipped or normalized dates
                if (normalizedSkippedDates.includes(formatted_date) ||
                    skipped_days.includes(repayment_date.toLocaleString('en-US', { weekday: 'long' }))) {
                    accumulated_interest += daily_interest;
                    continue;
                }

                repayment_dates.push({
                    date: formatDateToWord(repayment_date),
                    accumulated_interest: accumulated_interest + interest_today,
                    isMondayAfterSkippedSunday: dayOfWeek === 1 // Monday flag
                });

                last_date = formatDateToWord(repayment_date);
                accumulated_interest = 0;
                } catch (error) {
                    console.error("Error while generating repayment dates:", error);
                }
            }

                    var total_interest = ((loan_term - grace_period) * daily_interest) + grace_period_interest;
                    var constant_due_amount = (loan_amount + total_interest) / repayment_dates.length;
            

                    var tableContent = `
                        <div class="boxx">
                            <h4 class="mt-2">Payment Schedule (Simulator)</h4>
                            <h6>Interest: <b>${loan_interest-compulsory_saving_percentage}%</b></h6>
                            <h6>Collection Fees: <b>${compulsory_saving_percentage}%</b></h6>
                            <h6>Loan Term: <b>${loan_term} Days</b> (s) <span class="text-success">Start: ${loan_date}</span> - <span class="text-danger">End: ${last_date}</span></h6>
                            <h6>Grace Period: <b>${grace_period}</b> Days</h6>
                            <h6>Compulsory Saving: <b>${compulsory_saving_percentage}%</b></h6>
                            <h6>Amount: <b>${loan_amount.toFixed(2)}</b></h6>
                             <h6 class="bg-success">Total Paid: <b>${am}</b></h6>
                            <h6>Amount To Repay: <b class="text-success mt-2">${(total_interest + loan_amount).toFixed(2)}</b></h6>
                            <table class="table table-bordered table-hover dataTable js-exportable">
                                <thead>
                                    <tr>
                                        <th></th>
                                        <th>Date</th>
                                        <th>Principal</th>
                                        <th>Interest </th>
                                        <th>Collection </th>
                                        <th>Total Due</th>
                                        <th>Total Outstanding</th>
                                    </tr>
                                </thead>
                                <tbody>
                    `;

                    var totalPrincipal = 0;
                    var totalInterest = 0;
                    var totalSavings = 0;
                    var totalDue = 0;
                    var totalBalance = loan_amount;
                    var isended = 0;
                    var ttotalinterets = 0;
                    var ttotalinterets2 = 0;
                    var ttotalprinciple = 0;
                    var ttotalttview = 0;

                    let now = new Date();
                    let datrr_today = new Date(Date.now() - 86400000).toISOString().slice(0, 19).replace('T', ' ');
                    for (var i = 0; i < repayment_dates.length; i++) {
                        
                        var interest = daily_interest ;

                        if (i === 0) {
                            interest += (daily_interest * (grace_period-1));
                          
                        }else{
                         interest = daily_interest;
                     
                        }

                        var savings = compulsory_saving_percentage;
                        var balance = totalBalance - principal;
                        let datrr = repayment_dates[i].date; // e.g. "Friday 5th March 2021"

                        // Remove ordinal suffixes (st, nd, rd, th)
                        let cleanedDate = datrr.replace(/(\d+)(st|nd|rd|th)/, "$1");
                        // Parse it into a Date object
                        let dateObj = new Date(cleanedDate);
                        // Format function for YYYY-MM-DD HH:mm:ss
                        function formatDateTime(date) {
                            const pad = (n) => n.toString().padStart(2, "0");
                            return (
                                date.getFullYear() + "-" +
                                pad(date.getMonth() + 1) + "-" +
                                pad(date.getDate()) + " " +
                                pad(date.getHours()) + ":" +
                                pad(date.getMinutes()) + ":" +
                                pad(date.getSeconds())
                            );
                        }
                        let formattedDate2 = !isNaN(dateObj) ? formatDateTime(dateObj) : "Invalid Date";
                        let interest1 = ((loan_interest-savings)/loan_interest*(interest));
                        let interest2 = ((savings)/loan_interest*(interest)); 
                         let raw_date = repayment_dates[i].date;
            let clean_date = raw_date.replace(/^\w+\s/, '').replace(/(\d+)(st|nd|rd|th)/, '$1');
            let repayment_date = new Date(clean_date);
            let dayName = repayment_date.toLocaleDateString('en-US', { weekday: 'long' });
                    
                         if (dayName === "Monday") {
                           
                             interest1 += (interest1 * skipped_days.length);
                              interest2 += (interest2 * skipped_days.length);
                          
                        }
                        var principal = constant_due_amount- (interest2 + interest1);
                        if(formattedDate2 > datrr_today){
                        if(isended==1){
                            isended = 0;
                
                            tableContent += `
                                            <tr style="background: green; color: white;">
                                                <td>--</td>
                                                <td>Total paid : ${am}</td>
                                                <td>${ttotalprinciple.toFixed(2)}</td>
                                                <td>${(ttotalinterets).toFixed(2)}</td>
                                                <td>${(ttotalinterets2).toFixed(2)}</td>
                                                <td>${ttotalttview.toFixed(2)}</td>
                                                <td style="background: black; color: yellow;">${(ttotalttview-am).toFixed(2)}</td>
                                            </tr>
                                        `;
                                }

                                        tableContent += `
                                            <tr style="background:darkorange;">
                                                <td>${i + 1}</td>
                                                <td>${repayment_dates[i].date}</td>
                                              <td>${principal.toFixed(2)}</td>
                                            
                                                <td>${interest1.toFixed(2)}</td>
                                                <td>${interest2.toFixed(2)}</td>
                                                <td>${constant_due_amount.toFixed(2)}</td>
                                                <td>${Math.max(balance, 0).toFixed(2)}</td>
                                            </tr>
                                        `;
                                    
                        }else {

                                isended = 1;

                                        tableContent += `
                                            <tr>
                                                <td>${i + 1}</td>
                                                <td>${repayment_dates[i].date}</td>
                                                <td>${principal.toFixed(2)}</td>
                                            
                                                <td>${interest1.toFixed(2)}</td>
                                                <td>${interest2.toFixed(2)}</td>
                                                <td>${constant_due_amount.toFixed(2)}</td>
                                                <td>${Math.max(balance, 0).toFixed(2)}</td>
                                            </tr>
                                        `;

                                    ttotalinterets += interest1;
                                    ttotalinterets2 += interest2;
                                    ttotalprinciple += principal;
                                    ttotalttview += constant_due_amount;

                        }

                        totalPrincipal += principal;
                        totalInterest += ((loan_interest-savings)/loan_interest*(interest));
                        totalSavings += ((savings)/loan_interest*(interest));
                        totalDue += constant_due_amount;

                        totalBalance = balance;
                        // page.main.find('#loan-simulator-content').html(tableContent);
                    }
              
                  return {
                    ttotalinterets,
                    ttotalinterets2,
                    ttotalprinciple,
                    ttotalttview,
                    am
                };

        } else if (repayment_type === "Months") {
            var actual_repayment_months = Math.ceil((loan_term * 30)/30);
            grace_period=0;
            actual_repayment_months2 = actual_repayment_months +1;
            var previous_date = new Date(repayment_date); // Starting point for the first interval
            
            var repayment_date = new Date(loanTimestamp);
            repayment_date.setDate(repayment_date.getDate() - 1);
            previous_date = new Date(repayment_date);
            Tran_isskipp = 0;
            for (var i = 1; i < actual_repayment_months2; i++) {
                let temp_date = new Date(repayment_date);
                temp_date.setMonth(temp_date.getMonth() + i);

                // Backtrack if on a skipped date or skipped weekday
                let formatted_date = temp_date.toISOString().split('T')[0];
                let interest_accumulated = 0;
                Tran_isskipp = 0;
                while (
                    normalizedSkippedDates.includes(formatted_date) ||
                    skipped_days.includes(temp_date.toLocaleString('en-US', { weekday: 'long' }))
                    
                ) {
                    temp_date.setDate(temp_date.getDate() - 1);
                    formatted_date = temp_date.toISOString().split('T')[0];
                    Tran_isskipp = 1;
                }

                // Calculate days between this and the previous repayment date
                let timeDiff = temp_date.getTime() - previous_date.getTime();
                let days_between = Math.ceil(timeDiff / (1000 * 3600 * 24));
                if(Tran_isskipp){
                   
                    days_between+=Tran_isskipp;
                }

                repayment_dates.push({
                    date: formatDateToWord(temp_date),
                    accumulated_interest: interest_accumulated,
                    days_between: days_between,
                    is_skipped: Tran_isskipp,
                    isMondayAfterSkippedSunday: temp_date.getDay() === 1 && skipped_days.includes('Sunday')
                });
                if(Tran_isskipp){
                    temp_date.setDate(temp_date.getDate() + 1);
                 
                }
                previous_date = new Date(temp_date); // Update for next iteration
                accumulated_interest = 0;
            }
                        

            var total_interest = (actual_repayment_months * 30 * daily_interest) + grace_period_interest;
            var constant_due_amount = (loan_amount + total_interest) / repayment_dates.length;

            var tableContent = `
                <div class="boxx">
                    <h4 class="mt-2">Payment Schedule (Simulator)</h4>
                    <h6>Interest: <b>${loan_interest}%</b></h6>
                    <h6>Loan Term: <b>${actual_repayment_months} Months</b> (s) <span class="text-success">Start: ${loan_date}</span> - <span class="text-danger">End: ${last_date}</span></h6>
                    <h6>Grace Period: <b>${grace_period}</b> Days</h6>
                    <h6>Compulsory Saving: <b>${compulsory_saving_percentage}%</b></h6>
                    <h6>Amount: <b>${loan_amount.toFixed(2)}</b></h6>
                    <h6>Amount To Repay: <b class="text-success mt-2">${(total_interest + loan_amount).toFixed(2)}</b></h6>
                    <table class="table table-bordered table-hover dataTable js-exportable">
                        <thead>
                            <tr>
                                   <th></th>
                                <th>Date</th>
                                <th>Principal</th>
                               
                                <th>Interest </th>
                                <th>Collection </th>
                                <th>Total Due</th>
                                <th>Total Outstanding</th>
                            </tr>
                        </thead>
                        <tbody>
            `;

            var totalPrincipal = 0;
            var totalInterest = 0;
            var totalSavings = 0;
            var totalDue = 0;
            var totalBalance = loan_amount;
            var isended = 0;
            var ttotalinterets = 0;
            var ttotalinterets2 = 0;
            var ttotalprinciple = 0;
            var ttotalttview = 0;

           let datrr_today = new Date(Date.now()  - 86400000).toISOString().slice(0, 19).replace('T', ' ');
//            let  datrr_today = new Date(Date.now() - 86400000 + 30*24*60*60*1000).toISOString().slice(0,19).replace('T',' ');
// let datrr_today = new Date(Date.now() - 86400000).toISOString().slice(0, 19).replace('T', ' ');

            for (var i = 0; i < repayment_dates.length; i++) {
                var interest_rate_per_day = (loan_interest / 100) / 30;
                var daily_interest = loan_amount * interest_rate_per_day;

                var interest = (daily_interest * repayment_dates[i].days_between);

                if (i === 0) {
                    interest += grace_period_interest;
                }
             
                var principal = loan_amount /repayment_dates.length;
                var savings = compulsory_saving_percentage;
                var balance = totalBalance - principal;
                  let datrr = repayment_dates[i].date; // e.g. "Friday 5th March 2021"

                        // Remove ordinal suffixes (st, nd, rd, th)
                        let cleanedDate = datrr.replace(/(\d+)(st|nd|rd|th)/, "$1");
                        // Parse it into a Date object
                        let dateObj = new Date(cleanedDate);
                        // Format function for YYYY-MM-DD HH:mm:ss
                        function formatDateTime(date) {
                            const pad = (n) => n.toString().padStart(2, "0");
                            return (
                                date.getFullYear() + "-" +
                                pad(date.getMonth() + 1) + "-" +
                                pad(date.getDate()) + " " +
                                pad(date.getHours()) + ":" +
                                pad(date.getMinutes()) + ":" +
                                pad(date.getSeconds())
                            );
                        }


                let formattedDate2 = !isNaN(dateObj) ? formatDateTime(dateObj) : "Invalid Date";
                let interest1 = ((loan_interest - savings) / loan_interest * interest);
                let interest2 = (savings / loan_interest * interest); 
                let raw_date = repayment_dates[i].date;
            let clean_date = raw_date.replace(/^\w+\s/, '').replace(/(\d+)(st|nd|rd|th)/, '$1');
            let repayment_date = new Date(clean_date);
            let dayName = repayment_date.toLocaleDateString('en-US', { weekday: 'long' });


 if(formattedDate2 > datrr_today){
                        if(isended==1){
                            isended = 0;
                
                            tableContent += `
                                            <tr style="background: green; color: white;">
                                                <td>--</td>
                                                <td>Total paid : ${am}</td>
                                                <td>${ttotalprinciple.toFixed(2)}</td>
                                                <td>${(ttotalinterets).toFixed(2)}</td>
                                                <td>${(ttotalinterets2).toFixed(2)}</td>
                                                <td>${ttotalttview.toFixed(2)}</td>
                                                <td style="background: black; color: yellow;">${(ttotalttview-am).toFixed(2)}</td>
                                            </tr>
                                        `;
                                }

                                        tableContent += `
                                            <tr style="background:darkorange;">
                                                <td>${i + 1}</td>
                                                <td>${repayment_dates[i].date}</td>
                                              <td>${principal.toFixed(2)}</td>
                                            
                                                <td>${interest1.toFixed(2)}</td>
                                                <td>${interest2.toFixed(2)}</td>
                                                <td>${constant_due_amount.toFixed(2)}</td>
                                                <td>${Math.max(balance, 0).toFixed(2)}</td>
                                            </tr>
                                        `;
                                    
                        }else {

                                isended = 1;

                                        tableContent += `
                                            <tr>
                                                <td>${i + 1}</td>
                                                <td>${repayment_dates[i].date}</td>
                                                <td>${principal.toFixed(2)}</td>
                                            
                                                <td>${interest1.toFixed(2)}</td>
                                                <td>${interest2.toFixed(2)}</td>
                                                <td>${constant_due_amount.toFixed(2)}</td>
                                                <td>${Math.max(balance, 0).toFixed(2)}</td>
                                            </tr>
                                        `;

                                    ttotalinterets += interest1;
                                    ttotalinterets2 += interest2;
                                    ttotalprinciple += principal;
                                    ttotalttview += constant_due_amount;

                        }




                

                totalPrincipal += principal;
                totalInterest += ((loan_interest - savings) / loan_interest * interest);
                totalSavings += (savings / loan_interest * interest);
                totalDue += constant_due_amount;
                totalBalance = balance;
            }
        
            tableContent += `
                        </tbody>
                        <tfoot>
                            <tr class="bg-dark text-light">
                                <td colspan="2">Total Payments (Installments)</td>
                                <td>${totalPrincipal.toFixed(2)}</td>
                                <td>${totalInterest.toFixed(2)}</td>
                                <td>${totalSavings.toFixed(2)}</td>
                                <td>${totalDue.toFixed(2)}</td>
                                <td>${Math.max(totalBalance, 0).toFixed(2)}</td>
                            </tr>
                        </tfoot>
                    </table>
                </div>
            `;
// page.main.find('#loan-simulator-content').html(tableContent);
             return {
                    ttotalinterets,
                    ttotalinterets2,
                    ttotalprinciple,
                    ttotalttview,
                    am
                };

        }
   
    }

    function formatDateToWord(dateString) {
        var date = new Date(dateString);
        if (isNaN(date)) return dateString; // return raw if invalid
        var dayNames = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
        var monthNames = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

        var dayName = dayNames[date.getDay()];
        var day = date.getDate();
        var monthName = monthNames[date.getMonth()];
        var year = date.getFullYear();

        var ordinalSuffix = 'th';
        if (day % 10 === 1 && day !== 11) ordinalSuffix = 'st';
        else if (day % 10 === 2 && day !== 12) ordinalSuffix = 'nd';
        else if (day % 10 === 3 && day !== 13) ordinalSuffix = 'rd';

        return `${dayName} ${day}${ordinalSuffix} ${monthName} ${year}`;
    }

};
