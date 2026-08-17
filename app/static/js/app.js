// ======================================================
// OptiLedgerAI
// Employee Management JavaScript
// Version 1.1
// ======================================================


// ======================================================
// APPLICATION STARTUP
// ======================================================

document.addEventListener("DOMContentLoaded", () => {

    console.log("OptiLedgerAI Employee Module Loaded");

    initializeApplication();

});


// ======================================================
// INITIALIZE APPLICATION
// ======================================================

function initializeApplication() {

    registerAddEmployeeForm();

    registerEditButtons();

    registerEmployeeSearch();

    registerDeleteButtons();

}


// ======================================================
// UTILITY FUNCTIONS
// ======================================================

function showSuccess(message) {

    alert(message);

}


function showError(message) {

    alert(message);

}


// ======================================================
// ADD EMPLOYEE
// ======================================================

function registerAddEmployeeForm() {

    const form = document.getElementById("employeeForm");

    if (!form) {

        console.log("Employee form not found.");

        return;

    }

    form.addEventListener(
        "submit",
        submitEmployeeForm
    );

}


async function submitEmployeeForm(event) {

    event.preventDefault();

    const employee = {

        staff_no:
            document.getElementById("staff_no").value,

        first_name:
            document.getElementById("first_name").value,

        last_name:
            document.getElementById("last_name").value,

        email:
            document.getElementById("email").value,

        department:
            document.getElementById("department").value,

        designation:
            document.getElementById("designation").value,

        annual_salary:
            parseFloat(
                document.getElementById("annual_salary").value
            ),

        tax_id:
            document.getElementById("tax_id").value

    };


    try {

        const response = await fetch(
            "/employees/",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(employee)
            }
        );


        if (!response.ok) {

            let message = "Unable to add employee.";

            try {

                const errorData =
                    await response.json();

                if (errorData.detail) {
                    message = errorData.detail;
                }

            } catch (error) {

                console.error(
                    "Could not read error response:",
                    error
                );

            }

            throw new Error(message);

        }


        showSuccess(
            "Employee added successfully."
        );


        const modalElement =
            document.getElementById(
                "addEmployeeModal"
            );

        const modal =
            bootstrap.Modal.getInstance(
                modalElement
            );

        if (modal) {
            modal.hide();
        }


        document
            .getElementById("employeeForm")
            .reset();


        location.reload();

    }


    catch (error) {

        console.error(error);

        showError(error.message);

    }

}


// ======================================================
// EDIT EMPLOYEE
// ======================================================

function registerEditButtons() {

    const editButtons =
        document.querySelectorAll(".edit-btn");


    editButtons.forEach(button => {

        button.addEventListener(
            "click",
            function () {

                document.getElementById(
                    "edit_employee_id"
                ).value =
                    this.dataset.id;


                document.getElementById(
                    "edit_staff_no"
                ).value =
                    this.dataset.staff;


                document.getElementById(
                    "edit_first_name"
                ).value =
                    this.dataset.first;


                document.getElementById(
                    "edit_last_name"
                ).value =
                    this.dataset.last;


                document.getElementById(
                    "edit_email"
                ).value =
                    this.dataset.email;


                document.getElementById(
                    "edit_department"
                ).value =
                    this.dataset.department;


                document.getElementById(
                    "edit_designation"
                ).value =
                    this.dataset.designation;


                document.getElementById(
                    "edit_annual_salary"
                ).value =
                    this.dataset.salary;


                document.getElementById(
                    "edit_tax_id"
                ).value =
                    this.dataset.tax;

            }
        );

    });


    registerEditEmployeeForm();

}


// ======================================================
// REGISTER EDIT FORM
// ======================================================

function registerEditEmployeeForm() {

    const form =
        document.getElementById(
            "editEmployeeForm"
        );


    if (!form) {
        return;
    }


    form.addEventListener(
        "submit",
        submitEditEmployeeForm
    );

}


// ======================================================
// UPDATE EMPLOYEE
// ======================================================

async function submitEditEmployeeForm(event) {

    event.preventDefault();


    const employeeId =
        document.getElementById(
            "edit_employee_id"
        ).value;


    const employee = {

        staff_no:
            document.getElementById(
                "edit_staff_no"
            ).value,

        first_name:
            document.getElementById(
                "edit_first_name"
            ).value,

        last_name:
            document.getElementById(
                "edit_last_name"
            ).value,

        email:
            document.getElementById(
                "edit_email"
            ).value,

        department:
            document.getElementById(
                "edit_department"
            ).value,

        designation:
            document.getElementById(
                "edit_designation"
            ).value,

        annual_salary:
            parseFloat(
                document.getElementById(
                    "edit_annual_salary"
                ).value
            ),

        tax_id:
            document.getElementById(
                "edit_tax_id"
            ).value

    };


    try {

        const response = await fetch(

            `/employees/${employeeId}`,

            {

                method: "PUT",

                headers: {

                    "Content-Type":
                        "application/json"

                },

                body:
                    JSON.stringify(employee)

            }

        );


        if (!response.ok) {

            let message =
                "Unable to update employee.";


            try {

                const errorData =
                    await response.json();


                if (errorData.detail) {

                    message =
                        errorData.detail;

                }

            }

            catch (error) {

                console.error(
                    "Could not read error response:",
                    error
                );

            }


            throw new Error(message);

        }


        showSuccess(
            "Employee updated successfully."
        );


        const modalElement =
            document.getElementById(
                "editEmployeeModal"
            );


        const modal =
            bootstrap.Modal.getInstance(
                modalElement
            );


        if (modal) {

            modal.hide();

        }


        location.reload();

    }


    catch (error) {

        console.error(error);

        showError(error.message);

    }

}


// ======================================================
// LIVE EMPLOYEE SEARCH
// ======================================================

function registerEmployeeSearch() {

    const searchInput =
        document.getElementById(
            "employeeSearch"
        );


    if (!searchInput) {

        return;

    }


    searchInput.addEventListener(
        "keyup",
        function () {

            const keyword =
                this.value.toLowerCase();


            const rows =
                document.querySelectorAll(
                    "#employeeTable tr"
                );


            rows.forEach(row => {

                const text =
                    row.innerText.toLowerCase();


                if (text.includes(keyword)) {

                    row.style.display = "";

                }

                else {

                    row.style.display = "none";

                }

            });

        }
    );

}


// ======================================================
// DELETE EMPLOYEE
// ======================================================

function registerDeleteButtons() {

    const buttons =
        document.querySelectorAll(
            ".delete-btn"
        );


    buttons.forEach(button => {

        button.addEventListener(
            "click",
            async function () {

                const employeeId =
                    this.dataset.id;


                const employeeName =
                    this.dataset.name ||
                    "this employee";


                const confirmed =
                    confirm(
                        `Are you sure you want to deactivate ${employeeName}?`
                    );


                if (!confirmed) {

                    return;

                }


                try {

                    const response =
                        await fetch(

                            `/employees/${employeeId}`,

                            {
                                method: "DELETE"
                            }

                        );


                    if (!response.ok) {

                        let message =
                            "Unable to deactivate employee.";


                        try {

                            const errorData =
                                await response.json();


                            if (errorData.detail) {

                                message =
                                    errorData.detail;

                            }

                        }

                        catch (error) {

                            console.error(
                                "Could not read error response:",
                                error
                            );

                        }


                        throw new Error(message);

                    }


                    showSuccess(
                        "Employee deactivated successfully."
                    );


                    location.reload();

                }


                catch (error) {

                    console.error(error);

                    showError(
                        error.message
                    );

                }

            }
        );

    });

}
// ======================================================
// OptiLedgerAI
// Employee Compensation Management
// ======================================================


// ======================================================
// Compensation Utilities
// ======================================================

function getNumber(id) {

    const element = document.getElementById(id);

    if (!element) {
        return 0;
    }

    return parseFloat(element.value) || 0;
}


function formatCurrency(value) {

    return "₦" + value.toLocaleString(
        "en-NG",
        {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }
    );
}


// ======================================================
// Calculate Add Compensation
// ======================================================

function calculateAddCompensation() {

    const basic =
        getNumber("comp_basic");

    const housing =
        getNumber("comp_housing");

    const transport =
        getNumber("comp_transport");

    const meal =
        getNumber("comp_meal");

    const utility =
        getNumber("comp_utility");

    const responsibility =
        getNumber("comp_responsibility");

    const other =
        getNumber("comp_other");


    const gross =
        basic
        + housing
        + transport
        + meal
        + utility
        + responsibility
        + other;


    const pensionable =
        basic
        + housing
        + transport;


    const grossElement =
        document.getElementById(
            "addGrossSalary"
        );


    const pensionableElement =
        document.getElementById(
            "addPensionable"
        );


    if (grossElement) {

        grossElement.textContent =
            formatCurrency(gross);

    }


    if (pensionableElement) {

        pensionableElement.textContent =
            formatCurrency(pensionable);

    }

}


// ======================================================
// Calculate Edit Compensation
// ======================================================

function calculateEditCompensation() {

    const basic =
        getNumber("edit_comp_basic");

    const housing =
        getNumber("edit_comp_housing");

    const transport =
        getNumber("edit_comp_transport");

    const meal =
        getNumber("edit_comp_meal");

    const utility =
        getNumber("edit_comp_utility");

    const responsibility =
        getNumber("edit_comp_responsibility");

    const other =
        getNumber("edit_comp_other");


    const gross =
        basic
        + housing
        + transport
        + meal
        + utility
        + responsibility
        + other;


    const pensionable =
        basic
        + housing
        + transport;


    const grossElement =
        document.getElementById(
            "editGrossSalary"
        );


    const pensionableElement =
        document.getElementById(
            "editPensionable"
        );


    if (grossElement) {

        grossElement.textContent =
            formatCurrency(gross);

    }


    if (pensionableElement) {

        pensionableElement.textContent =
            formatCurrency(pensionable);

    }

}


// ======================================================
// Register Compensation Calculations
// ======================================================

function registerCompensationCalculations() {

    const addInputs =
        document.querySelectorAll(
            ".compensation-input"
        );


    addInputs.forEach(input => {

        input.addEventListener(
            "input",
            calculateAddCompensation
        );

    });


    const editInputs =
        document.querySelectorAll(
            ".edit-compensation-input"
        );


    editInputs.forEach(input => {

        input.addEventListener(
            "input",
            calculateEditCompensation
        );

    });


    calculateAddCompensation();

    calculateEditCompensation();

}


// ======================================================
// Add Compensation
// ======================================================

function registerAddCompensationForm() {

    const form =
        document.getElementById(
            "compensationForm"
        );


    if (!form) {
        return;
    }


    form.addEventListener(
        "submit",
        submitCompensationForm
    );

}


async function submitCompensationForm(event) {

    event.preventDefault();


    const compensation = {

        employee_id: parseInt(
            document.getElementById(
                "comp_employee_id"
            ).value
        ),

        effective_from:
            document.getElementById(
                "comp_effective_from"
            ).value,


        basic_salary:
            getNumber("comp_basic"),

        housing_allowance:
            getNumber("comp_housing"),

        transport_allowance:
            getNumber("comp_transport"),

        meal_allowance:
            getNumber("comp_meal"),

        utility_allowance:
            getNumber("comp_utility"),

        responsibility_allowance:
            getNumber(
                "comp_responsibility"
            ),

        other_allowances:
            getNumber("comp_other")

    };


    if (!compensation.employee_id) {

        showError(
            "Please select an employee."
        );

        return;
    }


    if (!compensation.effective_from) {

        showError(
            "Please select an effective date."
        );

        return;
    }


    try {

        const response = await fetch(
            "/compensations/",
            {

                method: "POST",

                headers: {

                    "Content-Type":
                        "application/json"

                },

                body:
                    JSON.stringify(
                        compensation
                    )

            }
        );


        if (!response.ok) {

            let message =
                "Unable to save compensation.";

            try {

                const data =
                    await response.json();

                if (data.detail) {

                    message =
                        data.detail;

                }

            } catch (error) {

                console.error(error);

            }


            throw new Error(message);

        }


        showSuccess(
            "Employee compensation saved successfully."
        );


        const modalElement =
            document.getElementById(
                "addCompensationModal"
            );


        const modal =
            bootstrap.Modal.getInstance(
                modalElement
            );


        if (modal) {

            modal.hide();

        }


        formResetCompensation();


        location.reload();

    }


    catch (error) {

        console.error(error);

        showError(
            error.message
        );

    }

}


// ======================================================
// Reset Add Compensation Form
// ======================================================

function formResetCompensation() {

    const form =
        document.getElementById(
            "compensationForm"
        );


    if (!form) {
        return;
    }


    form.reset();


    const employeeSelect =
        document.getElementById(
            "comp_employee_id"
        );


    if (employeeSelect) {

        employeeSelect.value = "";

    }


    const fields = [

        "comp_basic",
        "comp_housing",
        "comp_transport",
        "comp_meal",
        "comp_utility",
        "comp_responsibility",
        "comp_other"

    ];


    fields.forEach(id => {

        const element =
            document.getElementById(id);

        if (element) {

            element.value = "0";

        }

    });


    calculateAddCompensation();

}


// ======================================================
// Employee + Button
// ======================================================

function registerAddForEmployeeButtons() {

    const buttons =
        document.querySelectorAll(
            ".add-for-employee-btn"
        );


    buttons.forEach(button => {

        button.addEventListener(
            "click",
            function () {

                const employeeId =
                    this.dataset.employee;


                const employeeSelect =
                    document.getElementById(
                        "comp_employee_id"
                    );


                if (employeeSelect) {

                    employeeSelect.value =
                        employeeId;

                }

            }
        );

    });

}


// ======================================================
// Edit Compensation Buttons
// ======================================================

function registerEditCompensationButtons() {

    const buttons =
        document.querySelectorAll(
            ".edit-compensation-btn"
        );


    buttons.forEach(button => {

        button.addEventListener(
            "click",
            function () {

                document.getElementById(
                    "edit_compensation_id"
                ).value =
                    this.dataset.id;


                document.getElementById(
                    "edit_comp_employee_id"
                ).value =
                    this.dataset.employee;


                document.getElementById(
                    "edit_comp_effective_from"
                ).value =
                    this.dataset.effectiveFrom
                        .substring(0, 10);


                document.getElementById(
                    "edit_comp_basic"
                ).value =
                    this.dataset.basic;


                document.getElementById(
                    "edit_comp_housing"
                ).value =
                    this.dataset.housing;


                document.getElementById(
                    "edit_comp_transport"
                ).value =
                    this.dataset.transport;


                document.getElementById(
                    "edit_comp_meal"
                ).value =
                    this.dataset.meal;


                document.getElementById(
                    "edit_comp_utility"
                ).value =
                    this.dataset.utility;


                document.getElementById(
                    "edit_comp_responsibility"
                ).value =
                    this.dataset.responsibility;


                document.getElementById(
                    "edit_comp_other"
                ).value =
                    this.dataset.other;


                calculateEditCompensation();

            }
        );

    });

}


// ======================================================
// Update Compensation
// ======================================================

function registerEditCompensationForm() {

    const form =
        document.getElementById(
            "editCompensationForm"
        );


    if (!form) {
        return;
    }


    form.addEventListener(
        "submit",
        submitEditCompensationForm
    );

}


async function submitEditCompensationForm(event) {

    event.preventDefault();


    const compensationId =
        document.getElementById(
            "edit_compensation_id"
        ).value;


    const compensation = {

        employee_id: parseInt(
            document.getElementById(
                "edit_comp_employee_id"
            ).value
        ),

        effective_from:
            document.getElementById(
                "edit_comp_effective_from"
            ).value,


        basic_salary:
            getNumber("edit_comp_basic"),

        housing_allowance:
            getNumber("edit_comp_housing"),

        transport_allowance:
            getNumber("edit_comp_transport"),

        meal_allowance:
            getNumber("edit_comp_meal"),

        utility_allowance:
            getNumber("edit_comp_utility"),

        responsibility_allowance:
            getNumber(
                "edit_comp_responsibility"
            ),

        other_allowances:
            getNumber("edit_comp_other")

    };


    try {

        const response = await fetch(

            `/compensations/${compensationId}`,

            {

                method: "PUT",

                headers: {

                    "Content-Type":
                        "application/json"

                },

                body:
                    JSON.stringify(
                        compensation
                    )

            }

        );


        if (!response.ok) {

            let message =
                "Unable to update compensation.";

            try {

                const data =
                    await response.json();

                if (data.detail) {

                    message =
                        data.detail;

                }

            } catch (error) {

                console.error(error);

            }


            throw new Error(message);

        }


        showSuccess(
            "Employee compensation updated successfully."
        );


        const modalElement =
            document.getElementById(
                "editCompensationModal"
            );


        const modal =
            bootstrap.Modal.getInstance(
                modalElement
            );


        if (modal) {

            modal.hide();

        }


        location.reload();

    }


    catch (error) {

        console.error(error);

        showError(
            error.message
        );

    }

}


// ======================================================
// Initialize Compensation Module
// ======================================================

function initializeCompensationModule() {

    registerAddCompensationForm();

    registerAddForEmployeeButtons();

    registerEditCompensationButtons();

    registerEditCompensationForm();

    registerCompensationCalculations();

}


// ======================================================
// Start Compensation Module
// ======================================================

document.addEventListener(
    "DOMContentLoaded",
    () => {

        initializeCompensationModule();

    }
);
