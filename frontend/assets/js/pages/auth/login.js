/**
 * FadesOnWheelz
 * Login Page Controller
 */

import {
    login,
    validateSession,
    redirectByRole
} from "../../services/auth-service.js";


document.addEventListener("DOMContentLoaded", () => {

    // DOM elements
    const loginForm = document.getElementById("loginForm");

    const emailInput = document.getElementById("email");

    const passwordInput = document.getElementById("password");

    const loginButton = document.getElementById("loginButton");

    const loginButtonText = document.getElementById("loginButtonText");

    const loginAlert = document.getElementById("loginAlert");

    const togglePassword = document.getElementById("togglePassword");

    const currentYear = document.getElementById("currentYear");


    // Display current year.
    if (currentYear) {
        currentYear.textContent = new Date().getFullYear();
    }


    /**
     * Display an alert message.
     */
    function showAlert(message, type = "danger") {

        loginAlert.className = `alert alert-${type}`;

        loginAlert.textContent = message;

    }


    /**
     * Clear the alert message.
     */
    function clearAlert() {

        loginAlert.className = "alert d-none";

        loginAlert.textContent = "";

    }


    /**
     * Display field validation errors.
     */
    function setFieldError(input, message) {

        input.classList.add("is-invalid");

        const errorElement = document.getElementById(
            `${input.id}Error`
        );

        if (errorElement) {
            errorElement.textContent = message;
        }

    }


    /**
     * Clear field validation errors.
     */
    function clearFieldError(input) {

        input.classList.remove("is-invalid");

        const errorElement = document.getElementById(
            `${input.id}Error`
        );

        if (errorElement) {
            errorElement.textContent = "";
        }

    }


    /**
     * Validate login form.
     */
    function validateForm() {

        let isValid = true;

        clearFieldError(emailInput);

        clearFieldError(passwordInput);

        clearAlert();


        const email = emailInput.value.trim();

        const password = passwordInput.value;


        // Email validation.
        if (!email) {

            setFieldError(
                emailInput,
                "Please enter your email address."
            );

            isValid = false;

        } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {

            setFieldError(
                emailInput,
                "Please enter a valid email address."
            );

            isValid = false;

        }


        // Password validation.
        if (!password) {

            setFieldError(
                passwordInput,
                "Please enter your password."
            );

            isValid = false;

        } else if (password.length > 128) {

            setFieldError(
                passwordInput,
                "Password cannot exceed 128 characters."
            );

            isValid = false;

        }

        return isValid;

    }


    /**
     * Set login button loading state.
     */
    function setLoading(isLoading) {

        loginButton.disabled = isLoading;

        if (isLoading) {

            loginButtonText.innerHTML = `
                <span class="spinner-border spinner-border-sm me-2"
                      aria-hidden="true"></span>
                Signing in...
            `;

        } else {

            loginButtonText.textContent = "Sign In";

        }

    }


    /**
     * Toggle password visibility.
     */
    togglePassword.addEventListener("click", () => {

        const isPassword = passwordInput.type === "password";

        passwordInput.type = isPassword ? "text" : "password";

        togglePassword.innerHTML = isPassword
            ? '<i class="bi bi-eye-slash"></i>'
            : '<i class="bi bi-eye"></i>';

        togglePassword.setAttribute(
            "aria-label",
            isPassword ? "Hide password" : "Show password"
        );

    });


    /**
     * Remove validation errors while typing.
     */
    emailInput.addEventListener("input", () => {

        clearFieldError(emailInput);

    });


    passwordInput.addEventListener("input", () => {

        clearFieldError(passwordInput);

    });


    /**
     * Handle login form submission.
     */
    loginForm.addEventListener("submit", async (event) => {

        event.preventDefault();

        if (!validateForm()) {
            return;
        }

        setLoading(true);

        try {

            const user = await login(
                emailInput.value.trim(),
                passwordInput.value
            );

            if (!user.is_active) {

                showAlert(
                    "Your account is inactive. Please contact support."
                );

                return;

            }

            showAlert(
                "Login successful. Redirecting...",
                "success"
            );

            redirectByRole(user);

        } catch (error) {

            console.error("Login error:", error);

            if (error.status === 401) {

                showAlert("Incorrect email or password.");

            } else if (error.status === 403) {

                showAlert(
                    "Your account is inactive. Please contact support."
                );

            } else {

                showAlert(
                    "Unable to sign in right now. Please try again later."
                );

            }

        } finally {

            setLoading(false);

        }

    });


    /**
     * Redirect users who already have a valid session.
     */
    async function checkExistingSession() {

        loginButton.disabled = true;

        try {

            const user = await validateSession();

            if (user) {

                redirectByRole(user);

            }

        } finally {

            loginButton.disabled = false;

        }

    }


    checkExistingSession();

});
