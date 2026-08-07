// ======================================================
// OptiLedgerAI
// Employee Management JavaScript
// Version 1.0
// Part 1
// ======================================================

document.addEventListener("DOMContentLoaded", () => {

    console.log("OptiLedgerAI Employee Module Loaded");

    initializeApplication();

});


// ======================================================
// Initialize Application
// ======================================================

function initializeApplication() {

    registerAddEmployeeForm();

    registerEditButtons();

    registerEmployeeSearch();

    registerDeleteButtons();

}


// ======================================================
// Utility Functions
// ======================================================

function showSuccess(message) {

    alert(message);

}

function showError(message) {

    alert(message);

}


// ======================================================
// Add Employee
// ======================================================

function registerAddEmployeeForm() {

    const form = document.getElementById("employeeForm");

    if (!form) {

        console.log("Employee form not found.");

        return;

    }

    form.addEventListener("submit", submitEmployeeForm);

}


async function submitEmployeeForm(event) {

    event.preventDefault();

    const employee = {

        staff_no: document.getElementById("staff_no").value,

        first_name: document.getElementById("first_name").value,

        last_name: document.getElementById("last_name").value,

        email: document.getElementById("email").value,

        department: document.getElementById("department").value,

        designation: document.getElementById("designation").value,

        annual_salary: parseFloat(
            document.getElementById("annual_salary").value
        ),

        tax_id: document.getElementById("tax_id").value

    };

    try {

        const response = await fetch("/employees/", {

            method: "POST",

            headers: {

                "Content-Type": "application/json"

            },

            body: JSON.stringify(employee)

        });

        if (!response.ok) {

            throw new Error("Unable to add employee.");

        }

        showSuccess("Employee added successfully.");

        bootstrap.Modal
            .getInstance(
                document.getElementById("addEmployeeModal")
            )
            .hide();

        document.getElementById("employeeForm").reset();

        location.reload();

    }

    catch (error) {

        console.error(error);

        showError(error.message);

    }

}
// ======================================================
// Edit Employee
// ======================================================

function registerEditButtons() {

    const editButtons = document.querySelectorAll(".edit-btn");

    editButtons.forEach(button => {

        button.addEventListener("click", function () {

            document.getElementById("edit_employee_id").value =
                this.dataset.id;

            document.getElementById("edit_staff_no").value =
                this.dataset.staff;

            document.getElementById("edit_first_name").value =
                this.dataset.first;

            document.getElementById("edit_last_name").value =
                this.dataset.last;

            document.getElementById("edit_email").value =
                this.dataset.email;

            document.getElementById("edit_department").value =
                this.dataset.department;

            document.getElementById("edit_designation").value =
                this.dataset.designation;

            document.getElementById("edit_annual_salary").value =
                this.dataset.salary;

            document.getElementById("edit_tax_id").value =
                this.dataset.tax;

        });

    });

    registerEditEmployeeForm();

}


// ======================================================
// Register Edit Form
// ======================================================

function registerEditEmployeeForm() {

    const form = document.getElementById("editEmployeeForm");

    if (!form) return;

    form.addEventListener("submit", submitEditEmployeeForm);

}


// ======================================================
// Update Employee
// ======================================================

async function submitEditEmployeeForm(event) {

    event.preventDefault();

    const employeeId =
        document.getElementById("edit_employee_id").value;

    const employee = {

        staff_no:
            document.getElementById("edit_staff_no").value,

        first_name:
            document.getElementById("edit_first_name").value,

        last_name:
            document.getElementById("edit_last_name").value,

        email:
            document.getElementById("edit_email").value,

        department:
            document.getElementById("edit_department").value,

        designation:
            document.getElementById("edit_designation").value,

        annual_salary:
            parseFloat(
                document.getElementById("edit_annual_salary").value
            ),

        tax_id:
            document.getElementById("edit_tax_id").value

    };

    try {

        const response = await fetch(

            `/employees/${employeeId}`,

            {

                method: "PUT",

                headers: {

                    "Content-Type": "application/json"

                },

                body: JSON.stringify(employee)

            }

        );

        if (!response.ok) {

            throw new Error(
                "Unable to update employee."
            );

        }

        showSuccess(
            "Employee updated successfully."
        );

        bootstrap.Modal
            .getInstance(
                document.getElementById("editEmployeeModal")
            )
            .hide();

        location.reload();

    }

    catch (error) {

        console.error(error);

        showError(error.message);

    }

}
// ======================================================
// Live Employee Search
// ======================================================

registerEmployeeSearch();

function registerEmployeeSearch() {

    const searchInput =
        document.getElementById("employeeSearch");

    if (!searchInput) return;

    searchInput.addEventListener("keyup", function () {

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

    });

}

// ======================================================
// Delete Employee
// ======================================================

registerDeleteButtons();

function registerDeleteButtons() {

    const buttons =
        document.querySelectorAll(".delete-btn");

    buttons.forEach(button => {

        button.addEventListener("click", async function () {

            const employeeId =
                this.dataset.id;

            const confirmed = confirm(
                "Are you sure you want to delete this employee?"
            );

            if (!confirmed)
                return;

            try {

                const response = await fetch(

                    `/employees/${employeeId}`,

                    {
                        method: "DELETE"
                    }

                );

                if (!response.ok) {

                    throw new Error(
                        "Unable to delete employee."
                    );

                }

                showSuccess(
                    "Employee deleted successfully."
                );

                location.reload();

            }

            catch (error) {

                console.error(error);

                showError(error.message);

            }

        });

    });

}
