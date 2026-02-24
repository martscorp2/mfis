frappe.pages['loan-simulator'].on_page_load = function(wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Loan Simulator',
        single_column: true
    });

    page.main.html(`
        <section class="content">
            <div class="container">
                <div style="display: flex; justify-content: center; margin-bottom: 20px;">
                    <button class="btn btn-primary btn-icon mx-1" type="button" onclick="goBack()">
                        <i class="zmdi zmdi-arrow-left"></i> Go Back
                    </button>
                    <button class="btn btn-primary btn-icon mx-1" type="button" onclick="printdiv()">
                        <i class="zmdi zmdi-print"></i> Print
                    </button>
                    <a class="btn btn-primary btn-icon mx-1 text-light" href="calender.php" target="_blank">
                        <i class="zmdi zmdi-calendar"></i> Calendar
                    </a>
                </div>
                <div id="loan-simulator-content"></div>
            </div>
        </section>
    `);

    window.printdiv = function() {
        var printContents = document.getElementById("loan-simulator-content").innerHTML;
        var originalContents = document.body.innerHTML;
        var now = new Date();
        var formattedDate = now.toLocaleDateString("en-GB").replace(/\//g, "-"); // 19-08-2025
        var formattedTime = now.toLocaleTimeString("en-GB").replace(/:/g, "-");  // 11-05-22
    
        // Build PDF/print filename
        var reportTitle = "Loan Simulator Report - " + formattedDate + " " + formattedTime;
    
        // Change page title (used by Save as PDF)
        document.title = reportTitle;

        document.body.innerHTML = printContents;
        window.print();
        document.body.innerHTML = originalContents;
    };

    window.goBack = function() {
        window.history.back();
    };

    function getQueryParam(name) {
        const urlParams = new URLSearchParams(window.location.search);
        return urlParams.get(name);
    }

    // Retrieve parameters from URL
    var loan_date = getQueryParam('loanApprovalDate');



    var loan_amount = parseFloat(getQueryParam('principalAmount'));
    var loan_interest = parseFloat(getQueryParam('interestRate'));
    var loan_term = parseInt(getQueryParam('loanPeriod'));
    var grace_period = parseInt(getQueryParam('grace_period_on_disbursment')) || 0;
    var compulsory_saving_percentage = parseFloat(getQueryParam('collection_fees')) || 0;
    var repayment_type = getQueryParam('payment_intervals') || 'Days'; // Default to 'Days'
    var refNo = getQueryParam('refNo')|| 0; // Reference number for Loan Application Plus
    var loantype = getQueryParam('loantype')|| 0;
    var salarydate = getQueryParam('salarydate')|| 0;

frappe.call({
    method: "mfis.clients.get_loan_disbursement_date",
    args: { ref_no: refNo },
    callback: function (r) {
        if (r.message) {
            if (r.message.error) {
                frappe.msgprint({
                    title: "Not Found",
                    message: r.message.error,
                    indicator: "red"
                });
            } else {
                 loan_date = r.message.disbursement_date;
          

    // Check if parameters are missing
    if (!loan_date || isNaN(loan_amount) || isNaN(loan_interest) || isNaN(loan_term)) {
        // Prompt user for loan details if not available in URL
        frappe.prompt([
            { fieldtype: 'Date', label: 'Loan Approval Date', fieldname: 'loanApprovalDate', reqd: true },
            { fieldtype: 'Currency', label: 'Principal Amount', fieldname: 'principalAmount', reqd: true },
            { fieldtype: 'Float', label: 'Interest Rate (%)', fieldname: 'interestRate', reqd: true },
            { fieldtype: 'Int', label: 'Loan Period (Days)', fieldname: 'loanPeriod', reqd: true },
            { fieldtype: 'Select', fieldname: 'repaymentType', label: 'Repayment Type', options: 'Days\nWeeks\nMonths\nYears', default: repayment_type },
            { fieldtype: 'Int', label: 'Grace Period (Days)', fieldname: 'gracePeriod', reqd: false },
            { fieldtype: 'Float', label: 'Compulsory Saving (%)', fieldname: 'compulsorySavingPercentage', reqd: false }
        ], 
        function(values) {
            loan_date = values.loanApprovalDate;
            loan_amount = parseFloat(values.principalAmount);
            loan_interest = parseFloat(values.interestRate);
            loan_term = parseInt(values.loanPeriod);
            grace_period = parseInt(values.gracePeriod) || 0;
            compulsory_saving_percentage = parseFloat(values.compulsorySavingPercentage) || 0;
            repayment_type = values.repaymentType || 'Days';


            fetchSkippedDaysAndGenerateSchedule(loantype, getQueryParam('loanPeriod'));
        }, 
        'Enter Loan Details', 
        'Submit');
    } else {
        loan_tenure=getQueryParam('loanPeriod')

        // If parameters are available, generate loan schedule directly
            fetchSkippedDaysAndGenerateSchedule(loan_tenure,loan_tenure);
    }

           
            }
        }
    }
});


    function fetchSkippedDaysAndGenerateSchedule(tt, loan_tenure) {
        frappe.call({
            method: 'frappe.client.get',
            args: {
                doctype: 'Loan Application Plus',
                name: refNo
            },
            callback: function(response) {
                if (response.message) {
                    var calendarSettings = response.message['calendar_settings']; // Assuming this is the field pointing to Calendar Settings

                    // Fetch No Working Days2 from each Calendar Settings record
                    if (calendarSettings && calendarSettings.length > 0) {
              

                        Promise.all(calendarSettings).then(function(results) {
                            var allNoWorkingDays2 = results.flat();

                            var skipped_days = allNoWorkingDays2.map(record => record.day);
                            var skipped_dates = allNoWorkingDays2.map(record => record.date);

                            // Generate the loan schedule 
                            generateLoanSchedule(skipped_days, skipped_dates, tt, loan_tenure);
                        });
                    } else {
                        console.error('No Calendar Settings records found.');
                    }
                } else {
                    console.error('No data received from server.');
                }
            },
            error: function(err) {
                console.error('Error fetching Loan Application Plus record:', err);
            }
        });
    }

    

    function generateLoanSchedule(skipped_days, skipped_dates, tt, loan_tenure) {
        var loanTimestamp = new Date(loan_date).getTime();
        var loanTimestamp2 = new Date(salarydate).getTime();
        var interest_rate_per_day = (loan_interest / 100) / 30;
        var daily_interest = loan_amount * interest_rate_per_day;
        var interestset = loan_interest -compulsory_saving_percentage; 


        let totalrr =
            (((compulsory_saving_percentage / 100) / 30) * loan_amount * loan_tenure) +
            (((interestset / 100) / 30) * loan_amount * loan_tenure);




        // Normalize skipped_dates to "YYYY-MM-DD" format
        var normalizedSkippedDates = skipped_dates.map(date => {
            var d = new Date(date);
            return d.toISOString().split('T')[0]; // "YYYY-MM-DD" format
        });

        var repayment_dates = [];
        var last_date = "";
        var grace_period_interest = 0;
        var accumulated_interest = 0;

  

    


// Full Salary Loan Simulator with corrected first installment logic (first installment always same month if disbursement before salary day)
if (/SALARY/i.test(loantype)) {

    grace_period = 0;

    let disbursement_date = new Date(loanTimestamp);
    let salary_date_ref   = new Date(loanTimestamp2);

    let salary_day = salary_date_ref.getDate();

    function getInstallmentDate(year, month, day) {
        let lastDay = new Date(year, month + 1, 0).getDate();
        return new Date(year, month, Math.min(day, lastDay));
    }

    let sameMonthSalaryDate = getInstallmentDate(disbursement_date.getFullYear(), disbursement_date.getMonth(), salary_day);

    // Corrected logic: first installment is same month salary day if disbursement <= salary day
    let firstPayment;
    if (disbursement_date.getDate() <= salary_day) {
        firstPayment = sameMonthSalaryDate;
    } else {
        firstPayment = getInstallmentDate(disbursement_date.getFullYear(), disbursement_date.getMonth() + 1, salary_day);
    }

    let repayment_dates = [];
    let first_date = "";
    let last_date = "";

    for (let i = 0; i < loan_tenure; i++) {
    let year  = firstPayment.getFullYear();
    let month = firstPayment.getMonth() + i;

    // get installment date
    let installmentDate = getInstallmentDate(year, month, salary_day);
    repayment_dates.push(installmentDate);

    // get total days in this month
    let totalDaysInMonth = new Date(year, month + 1, 0).getDate();

    }

    let disbursementDate = new Date(loanTimestamp); 
    disbursementDate.setDate(disbursementDate.getDate() - 2);

    var daily_interestr = 0;
    var daily_interestr2 = 0;
var interestset = loan_interest-compulsory_saving_percentage;

    for (let i = 0; i < repayment_dates.length; i++) {

    let currentRepaymentDate = new Date(repayment_dates[i]);

    // calculate difference
    let diffMs = currentRepaymentDate - disbursementDate;
    let diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

     daily_interestr += ((loan_amount * (interestset/100))/30*diffDays);
 daily_interestr2 += ((loan_amount * (compulsory_saving_percentage/100))/30*diffDays);
    // alert(
    //     "Installment " + (i + 1) +
     
    //     "\nDifference: " + diffDays + " days" +
    //     "\nInterest: " + daily_interestr2 + ""
    // );

    // ✅ update disbursement date for next loop
    disbursementDate = currentRepaymentDate;
}

daily_interestr = daily_interestr/repayment_dates.length;
daily_interestr2 = daily_interestr2/repayment_dates.length;


    if (repayment_dates.length > 0) {
        first_date = formatDateToWord(repayment_dates[0]);
        last_date = formatDateToWord(repayment_dates[repayment_dates.length - 1]);
    }

    let principal_per_installment = loan_amount / loan_tenure;

    let interest_per_installment = (loan_amount * (loan_interest / 100)) / loan_tenure;
    let collections_per_installment = (loan_amount * (compulsory_saving_percentage / 100)) / loan_tenure;
    let total_per_installment = principal_per_installment + interest_per_installment + collections_per_installment;

    let total_interest = loan_amount * ((loan_interest+compulsory_saving_percentage) / 100);
    let total_collections = loan_amount * (compulsory_saving_percentage / 100);

  




    let amount_to_repay = loan_amount + daily_interestr + daily_interestr2;

    loan_date = formatDateToWord(loan_date);

    function getPaydayText(date) {
        const day = date.getDate();
        let suffix = "th";
        if (day % 10 === 1 && day !== 11) suffix = "st";
        else if (day % 10 === 2 && day !== 12) suffix = "nd";
        else if (day % 10 === 3 && day !== 13) suffix = "rd";
        return `every ${day}${suffix}`;
    }

    let payday_text = repayment_dates.length > 0 ? getPaydayText(repayment_dates[0]) : "";
    
  

      

    let tableContent = `
<div class="boxx">
<h4 class="mt-2">Payment Schedule (Salary Loan)</h4>
<h6>Disbursement Date : <b>${formatDateToWord(disbursement_date)}</b></h6>
<h6>Salary Payment Day : <b>${payday_text}</b></h6>
<h6>Interest: <b>${interestset}%</b></h6>
<h6>Collection Fees: <b>${compulsory_saving_percentage}%</b></h6>
<h6>Loan Tenure: <b>${loan_tenure} Months</b> <span class="text-success">Start: ${formatDateToWord(disbursement_date)}</span> - <span class="text-danger">End: ${last_date}</span></h6>
<h6>Amount: <b>${loan_amount.toFixed(2)}</b></h6>
<h6>Amount To Repay: <b class="text-success mt-2">${amount_to_repay.toFixed(2)}</b></h6>
<table class="table table-bordered table-hover">
<thead>
<tr>
<th>Date</th><th>Principal</th><th>Interest</th><th>Collections</th><th>Total Installment</th>
</tr>
</thead>
<tbody>
`;

    let totalPrincipal = 0, totalInterestSum = 0, totalCollectionsSum = 0, totalInstallmentSum = 0;
total_per_installment = (daily_interestr+daily_interestr2)+principal_per_installment;
    repayment_dates.forEach(date => {
        tableContent += `<tr>
<td>${formatDateToWord(date)}</td>
<td>${principal_per_installment.toFixed(2)}</td>
<td>${daily_interestr.toFixed(2)}</td>
<td>${daily_interestr2.toFixed(2)}</td>
<td>${total_per_installment.toFixed(2)}</td>
</tr>`;

        totalPrincipal += principal_per_installment;
        totalInterestSum += daily_interestr;
        totalCollectionsSum += daily_interestr2;
        totalInstallmentSum += total_per_installment;
    });

    tableContent += `
</tbody>
<tfoot>
<tr class="bg-dark text-light">
<td>Totals</td>
<td>${totalPrincipal.toFixed(2)}</td>
<td>${totalInterestSum.toFixed(2)}</td>
<td>${totalCollectionsSum.toFixed(2)}</td>
<td>${totalInstallmentSum.toFixed(2)}</td>
</tr>
</tfoot>
</table>
</div>`;

    page.main.find('#loan-simulator-content').html(tableContent);
}






else{
    if (repayment_type === "Days") {

    var actual_repayment_days = loan_term - grace_period;

    for (var i = 0; i < grace_period ; i++) {
        grace_period_interest += daily_interest;
    }

    for (var i = grace_period; i < loan_term; i++) {
        var repayment_date = new Date(loanTimestamp + i * 24 * 60 * 60 * 1000);
        var formatted_date = repayment_date.toISOString().split('T')[0]; // "YYYY-MM-DD" format

        if (normalizedSkippedDates.includes(formatted_date) || skipped_days.includes(repayment_date.toLocaleString('en-US', { weekday: 'long' }))) {
            accumulated_interest += daily_interest;
            continue;
        }

        repayment_dates.push({
            date: formatDateToWord(repayment_date), // Format the date here
            accumulated_interest: accumulated_interest,
            isMondayAfterSkippedSunday: repayment_date.getDay() === 1 && skipped_days.includes('Sunday')
        });

        last_date = formatDateToWord(repayment_date);
        accumulated_interest = 0;
    }

    var total_interest = totalrr;
    var constant_due_amount = (loan_amount + totalrr) / repayment_dates.length;
      // alert(constant_due_amount);
    // alert(repayment_dates.length);

    var lastRepaymentIndex = repayment_dates.length - 1;

    var tableContent = `
        <div class="boxx">
            <h4 class="mt-2">Payment Schedule (Simulator)</h4>
            <h6>Interest: <b>${loan_interest - compulsory_saving_percentage}%</b></h6>
            <h6>Collection Fees: <b>${compulsory_saving_percentage}%</b></h6>
            <h6>Loan Term: <b>${loan_term} Days</b> (s) <span class="text-success">Start: ${loan_date}</span> - <span class="text-danger">End: ${last_date}</span></h6>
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

    for (var i = 0; i < repayment_dates.length; i++) {
        var interest = daily_interest + repayment_dates[i].accumulated_interest;

        if (totalPrincipal === 0) {
            interest += grace_period_interest;
        }
        var principal = constant_due_amount - interest;

           
        if (totalPrincipal == loan_amount) {

            // everything paid becomes excess
            var excess = totalPrincipal - loan_amount;

            interest = interest + excess;
           

        } else if ((totalPrincipal + principal) > loan_amount) {

            // calculate excess for this payment
            var excess = (totalPrincipal + principal) - loan_amount;

            interest = interest + excess;
            principal = constant_due_amount - interest;
            
        }


       
        var savings = compulsory_saving_percentage;
        var balance = totalBalance - principal;

        tableContent += `
            <tr>
                <td>${i + 1}</td>
                <td>${repayment_dates[i].date}</td>
                <td>${principal.toFixed(2)}</td>
                <td>${((loan_interest - savings) / loan_interest * (interest)).toFixed(2)}</td>
                <td>${((savings) / loan_interest * (interest)).toFixed(2)}</td>
                <td>${constant_due_amount.toFixed(2)}</td>
                <td>${Math.max(balance, 0).toFixed(2)}</td>
            </tr>
        `;

        totalPrincipal += principal;
        totalInterest += ((loan_interest - savings) / loan_interest * (interest));
        totalSavings += ((savings) / loan_interest * (interest));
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

    page.main.find('#loan-simulator-content').html(tableContent);

}

        if (repayment_type === "Weeks") {
            var actual_repayment_weeks = loan_term - grace_period;
            var weekly_interest = daily_interest * 8;
        
            // Add grace period interest
            for (var i = 0; i < grace_period-1; i++) {
                grace_period_interest += weekly_interest;
            }
        
            var currentWeek = grace_period;
            var weeksGenerated = 0;
        
            while (weeksGenerated < actual_repayment_weeks) {
                var repayment_date = new Date(loanTimestamp + currentWeek * 7 * 24 * 60 * 60 * 1000);
                var formatted_date = repayment_date.toISOString().split('T')[0];
        
                // Skip if date or weekday is skipped
                if (normalizedSkippedDates.includes(formatted_date) || skipped_days.includes(repayment_date.toLocaleString('en-US', { weekday: 'long' }))) {
                    accumulated_interest += weekly_interest;
                    currentWeek++;
                    continue;
                }
        
                repayment_dates.push({
                    date: formatDateToWord(repayment_date),
                    accumulated_interest: accumulated_interest,
                    isMondayAfterSkippedSunday: repayment_date.getDay() === 1 && skipped_days.includes('Sunday')
                });
        
                last_date = formatDateToWord(repayment_date);
                accumulated_interest = 0;
                currentWeek++;
                weeksGenerated++;
            }
        
            var total_interest = (actual_repayment_weeks * weekly_interest) + grace_period_interest;
            var constant_due_amount = (loan_amount + total_interest) / repayment_dates.length;
        
            var tableContent = `
                <div class="boxx">
                    <h4 class="mt-2">Payment Schedule (Simulator)</h4>
                    <h6>Interest: <b>${loan_interest - compulsory_saving_percentage}%</b></h6>
                    <h6>Collection Fees: <b>${compulsory_saving_percentage}%</b></h6>
                    <h6>Loan Term: <b>${loan_term} Weeks</b> <span class="text-success">Start: ${loan_date}</span> - <span class="text-danger">End: ${last_date}</span></h6>
                    <h6>Grace Period: <b>${grace_period}</b> Weeks</h6>
                    <h6>Compulsory Saving: <b>${compulsory_saving_percentage}%</b></h6>
                    <h6>Amount: <b>${loan_amount.toFixed(2)}</b></h6>
                    <h6>Amount To Repay: <b class="text-success mt-2">${(total_interest + loan_amount).toFixed(2)}</b></h6>
                    <table class="table table-bordered table-hover dataTable js-exportable">
                        <thead>
                            <tr>
                                <th>#</th>
                                <th>Date</th>
                                <th>Principal</th>
                                <th>Interest</th>
                                <th>Collection</th>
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
        
            for (var i = 0; i < repayment_dates.length; i++) {
                var interest = weekly_interest + repayment_dates[i].accumulated_interest;
        
                if (i === 0) {
                    interest += grace_period_interest;
                }
        
                var principal = constant_due_amount - interest;
                var savings = compulsory_saving_percentage;
                var balance = totalBalance - principal;
        
                tableContent += `
                    <tr>
                        <td>${i + 1}</td>
                        <td>${repayment_dates[i].date}</td>
                        <td>${principal.toFixed(2)}</td>
                        <td>${((loan_interest - savings) / loan_interest * interest).toFixed(2)}</td>
                        <td>${(savings / loan_interest * interest).toFixed(2)}</td>
                        <td>${constant_due_amount.toFixed(2)}</td>
                        <td>${Math.max(balance, 0).toFixed(2)}</td>
                    </tr>
                `;
        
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
        
            page.main.find('#loan-simulator-content').html(tableContent);
        }
        
        
        else if (repayment_type === "Months") {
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

                tableContent += `
                    <tr>
                          <td>${i + 1}</td>
                        <td>${repayment_dates[i].date}</td>
                        <td>${principal.toFixed(2)}</td>
                        <td>${((loan_interest - savings) / loan_interest * interest).toFixed(2)}</td>
                        <td>${(savings / loan_interest * interest).toFixed(2)}</td>
                        <td>${constant_due_amount.toFixed(2)}</td>
                        <td>${Math.max(balance, 0).toFixed(2)}</td>
                    </tr>
                `;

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

            page.main.find('#loan-simulator-content').html(tableContent);

        } else if (repayment_type === "Years") {
            var actual_repayment_years = Math.ceil(loan_term / 365);

            for (var i = 0; i < actual_repayment_years; i++) {
                var repayment_date = new Date(loanTimestamp + i * 365 * 24 * 60 * 60 * 1000);
                var formatted_date = repayment_date.toISOString().split('T')[0]; // "YYYY-MM-DD" format

                if (normalizedSkippedDates.includes(formatted_date) || skipped_days.includes(repayment_date.toLocaleString('en-US', { weekday: 'long' }))) {
                    accumulated_interest += daily_interest * 365;
                    continue;
                }

                repayment_dates.push({
                    date: formatDateToWord(repayment_date),
                    accumulated_interest: accumulated_interest,
                    isMondayAfterSkippedSunday: repayment_date.getDay() === 1 && skipped_days.includes('Sunday')
                });

                last_date = formatDateToWord(repayment_date);
                accumulated_interest = 0;
            }

            var total_interest = (actual_repayment_years * 365 * daily_interest) + grace_period_interest;
            var constant_due_amount = (loan_amount + total_interest) / repayment_dates.length;

            var tableContent = `
                <div class="boxx">
                    <h4 class="mt-2">Payment Schedule (Simulator)</h4>
                    <h6>Interest: <b>${loan_interest}%</b></h6>
                    <h6>Loan Term: <b>${actual_repayment_years} Years</b> (s) <span class="text-success">Start: ${loan_date}</span> - <span class="text-danger">End: ${last_date}</span></h6>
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

            for (var i = 0; i < repayment_dates.length; i++) {
                var interest = (daily_interest * 365) + repayment_dates[i].accumulated_interest;

                if (i === 0) {
                    interest += grace_period_interest;
                }

                var principal = constant_due_amount - interest;
                var savings = compulsory_saving_percentage;
                var balance = totalBalance - principal;

                tableContent += `
                    <tr>
                       <td>${i + 1}</td>
                        <td>${repayment_dates[i].date}</td>
                        <td>${principal.toFixed(2)}</td>
                        <td>${((loan_interest - savings) / loan_interest * interest).toFixed(2)}</td>
                        <td>${(savings / loan_interest * interest).toFixed(2)}</td>
                        <td>${constant_due_amount.toFixed(2)}</td>
                        <td>${Math.max(balance, 0).toFixed(2)}</td>
                    </tr>
                `;

                totalPrincipal += principal;
                totalInterest += interest;
                totalSavings += savings;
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
                               <td></td>
                                 <td></td>
                                <td>${totalDue.toFixed(2)}</td>
                                <td>${Math.max(totalBalance, 0).toFixed(2)}</td>
                            </tr>
                        </tfoot>
                    </table>
                </div>
            `;

            page.main.find('#loan-simulator-content').html(tableContent);

        } else {
            console.error('Unknown repayment type.');
        }

    }
    }
    
  
    function formatDateToWord(dateString) {
        var date = new Date(dateString);
        var dayNames = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
        var monthNames = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    
        var dayName = dayNames[date.getDay()];
        var day = date.getDate();
        var monthName = monthNames[date.getMonth()];
        var year = date.getFullYear();
    
        // Add ordinal suffix
        var ordinalSuffix;
        if (day >= 1 && day <= 3 || day >= 21 && day <= 23) {
            ordinalSuffix = 'st';
        } else if (day >= 4 && day <= 20 || day >= 24 && day <= 30) {
            ordinalSuffix = 'th';
        } else if (day === 31) {
            ordinalSuffix = 'st';
        }
    
        return `${dayName} ${day}${ordinalSuffix} ${monthName} ${year}`;
    }


  
};
