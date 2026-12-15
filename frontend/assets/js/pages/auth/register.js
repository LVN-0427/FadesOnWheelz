/**
 * FadesOnWheelz
 * Registration Page Controller
 *
 * Handles customer registration, form validation,
 * password visibility and API feedback.
 */

import { registerCustomer } from "../../services/auth-service.js";


document.addEventListener("DOMContentLoaded", () => {

    // =========================================
    // DOM ELEMENTS
    // =========================================

    const registerForm = document.getElementById("registerForm");

    const fullNameInput = document.getElementById("fullName");
    const emailInput = document.getElementById("email");
    const passwordInput = document.getElementById("password");
    const confirmPasswordInput = document.getElementById("confirmPassword");

    const registerButton = document.getElementById("registerButton");
    const registerButtonText = document.getElementById("registerButtonText");

    const registerAlert = document.getElementById("registerAlert");

    const togglePassword = document.getElementById("togglePassword");
    const toggleConfirmPassword = document.getElementById("toggleConfirmPassword");

    const currentYear = document.getElementById("currentYear");


    // =========================================
    // INITIAL PAGE SETUP
    // =========================================

    if (currentYear) {
        currentYear.textContent = new Date().getFullYear();
    }

    if (!registerForm) {
        console.error("Registration form could not be found.");
        return;
    }


    // =========================================
    // FIELD VALIDATION HELPERS
    // =========================================

    function showFieldError(input, errorId, message) {

        const errorElement = document.getElementById(errorId);

        if (!input || !errorElement) {
            return;
        }

        input.classList.add("is-invalid");
        input.setAttribute("aria-invalid", "true");

        errorElement.textContent = message;

    }


    function clearFieldError(input, errorId) {

        const errorElement = document.getElementById(errorId);

        if (!input || !errorElement) {
            return;
        }

        input.classList.remove("is-invalid");
        input.removeAttribute("aria-invalid");

        errorElement.textContent = "";

    }


    function clearAllFieldErrors() {

        clearFieldError(fullNameInput, "fullNameError");
        clearFieldError(emailInput, "emailError");
        clearFieldError(passwordInput, "passwordError");
        clearFieldError(confirmPasswordInput, "confirmPasswordError");

    }


    // =========================================
    // ALERT HELPERS
    // =========================================

    function showAlert(message, type = "danger") {

        registerAlert.textContent = message;

        registerAlert.className = `alert alert-${type}`;

        registerAlert.classList.remove("d-none");

    }


    function hideAlert() {

        registerAlert.textContent = "";

        registerAlert.className = "alert d-none";

    }


    // =========================================
    // EMAIL VALIDATION
    // =========================================

    function isValidEmail(email) {

        const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

        return emailPattern.test(email);

    }


    // =========================================
    // FORM VALIDATION
    // =========================================

    function validateForm() {

        clearAllFieldErrors();

        let isValid = true;

        const fullName = fullNameInput.value.trim();
        const email = emailInput.value.trim();
        const password = passwordInput.value;
        const confirmPassword = confirmPasswordInput.value;


        // Full name

        if (fullName.length < 2) {

            showFieldError(
                fullNameInput,
                "fullNameError",
                "Full name must contain at least 2 characters."
            );

            isValid = false;

        } else if (fullName.length > 120) {

            showFieldError(
                fullNameInput,
                "fullNameError",
                "Full name cannot exceed 120 characters."
            );

            isValid = false;

        }


        // Email

        if (!email) {

            showFieldError(
                emailInput,
                "emailError",
                "Please enter your email address."
            );

            isValid = false;

        } else if (!isValidEmail(email)) {

            showFieldError(
                emailInput,
                "emailError",
                "Please enter a valid email address."
            );

            isValid = false;

        } else if (email.length > 255) {

            showFieldError(
                emailInput,
                "emailError",
                "Email address is too long."
            );

            isValid = false;

        }


        // Password

        if (password.length < 8) {

            showFieldError(
                passwordInput,
                "passwordError",
                "Password must contain at least 8 characters."
            );

            isValid = false;

        } else if (password.length > 128) {

            showFieldError(
                passwordInput,
                "passwordError",
                "Password cannot exceed 128 characters."
            );

            isValid = false;

        }


        // Confirm password

        if (!confirmPassword) {

            showFieldError(
                confirmPasswordInput,
                "confirmPasswordError",
                "Please confirm your password."
            );

            isValid = false;

        } else if (password !== confirmPassword) {

            showFieldError(
                confirmPasswordInput,
                "confirmPasswordError",
                "Passwords do not match."
            );

            isValid = false;

        }


        return isValid;

    }


    // =========================================
    // PASSWORD VISIBILITY
    // =========================================

    function setupPasswordToggle(button, input) {

        if (!button || !input) {
            return;
        }

        button.addEventListener("click", () => {

            const isPasswordHidden = input.type === "password";

            input.type = isPasswordHidden ? "text" : "password";

            const icon = button.querySelector("i");

            if (icon) {

                icon.classList.toggle("bi-eye", !isPasswordHidden);
                icon.classList.toggle("bi-eye-slash", isPasswordHidden);

            }

            button.setAttribute(
                "aria-label",
                isPasswordHidden ? "Hide password" : "Show password"
            );

        });

    }


    setupPasswordToggle(togglePassword, passwordInput);

    setupPasswordToggle(toggleConfirmPassword, confirmPasswordInput);


    // =========================================
    // BUTTON LOADING STATE
    // =========================================

    function setLoading(isLoading) {

        registerButton.disabled = isLoading;

        if (isLoading) {

            registerButtonText.innerHTML = `
                <span class="spinner-border spinner-border-sm me-2"
                      role="status"
                      aria-hidden="true"></span>
                Creating account...
            `;

        } else {

            registerButtonText.textContent = "Create Account";

        }

    }


    // =========================================
    // API ERROR HANDLING
    // =========================================

    function getApiErrorMessage(error) {

        const detail = error?.data?.detail;

        if (typeof detail === "string") {
            return detail;
        }

        if (Array.isArray(detail)) {

            return detail
                .map(item => item.msg || "Invalid input.")
                .join(" ");

        }

        return error?.message || "Something went wrong. Please try again.";

    }


    // =========================================
    // INPUT EVENT LISTENERS
    // =========================================

    fullNameInput.addEventListener("input", () => {

        clearFieldError(fullNameInput, "fullNameError");

        hideAlert();

    });


    emailInput.addEventListener("input", () => {

        clearFieldError(emailInput, "emailError");

        hideAlert();

    });


    passwordInput.addEventListener("input", () => {

        clearFieldError(passwordInput, "passwordError");

        if (confirmPasswordInput.value) {
            clearFieldError(confirmPasswordInput, "confirmPasswordError");
        }

        hideAlert();

    });


    confirmPasswordInput.addEventListener("input", () => {

        clearFieldError(confirmPasswordInput, "confirmPasswordError");

        hideAlert();

    });


    // =========================================
    // REGISTRATION SUBMISSION
    // =========================================

    registerForm.addEventListener("submit", async (event) => {

        event.preventDefault();

        hideAlert();

        if (!validateForm()) {
            return;
        }

        const userData = {
            full_name: fullNameInput.value.trim(),
            email: emailInput.value.trim(),
            password: passwordInput.value
        };

        setLoading(true);

        try {

            await registerCustomer(userData);

            showAlert(
                "Your account has been created successfully. You can now sign in.",
                "success"
            );

            registerForm.reset();

            clearAllFieldErrors();

            registerButtonText.textContent = "Account Created";

            registerButton.disabled = true;

            // Restore the button after the success feedback.
            window.setTimeout(() => {

                registerButton.disabled = false;
                registerButtonText.textContent = "Create Account";

            }, 2500);

        } catch (error) {

            console.error("Registration failed:", error);

            showAlert(
                getApiErrorMessage(error),
                "danger"
            );

        } finally {

            if (!registerButtonText.textContent.includes("Account Created")) {
                setLoading(false);
            }

        }

    });


    console.log("FadesOnWheelz registration controller initialized.");

});
