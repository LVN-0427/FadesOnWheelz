/**
 * FadesOnWheelz
 * Authentication Service
 *
 * Handles login, registration, session management
 * and user authentication state.
 */

import { apiClient } from "../api/api-client.js";

import { API_ENDPOINTS } from "../config/api-config.js";


/**
 * Store the authenticated user's information.
 */
function storeUser(user) {

    sessionStorage.setItem(
        "current_user",
        JSON.stringify(user)
    );

}


/**
 * Retrieve the stored user information.
 */
export function getStoredUser() {

    const user = sessionStorage.getItem("current_user");

    return user ? JSON.parse(user) : null;

}


/**
 * Register a new customer account.
 */
export async function registerCustomer(userData) {

    return apiClient.post(
        API_ENDPOINTS.AUTH.REGISTER,
        userData,
        {
            requiresAuth: false
        }
    );

}


/**
 * Authenticate a user.
 */
export async function login(email, password) {

    const tokenResponse = await apiClient.post(
        API_ENDPOINTS.AUTH.LOGIN,
        {
            email,
            password
        },
        {
            requiresAuth: false
        }
    );

    sessionStorage.setItem(
        "access_token",
        tokenResponse.access_token
    );

    try {

        const user = await getCurrentUser();

        storeUser(user);

        return user;

    } catch (error) {

        logout();

        throw error;

    }

}


/**
 * Retrieve the currently authenticated user.
 */
export async function getCurrentUser() {

    return apiClient.get(
        API_ENDPOINTS.AUTH.ME
    );

}


/**
 * Check whether a valid authenticated session exists.
 */
export async function validateSession() {

    const token = sessionStorage.getItem("access_token");

    if (!token) {
        return null;
    }

    try {

        const user = await getCurrentUser();

        storeUser(user);

        return user;

    } catch (error) {

        logout();

        return null;

    }

}


/**
 * Log out the current user.
 */
export function logout() {

    sessionStorage.removeItem("access_token");

    sessionStorage.removeItem("current_user");

}


/**
 * Redirect users according to their account role.
 */
export function redirectByRole(user) {

    if (!user || !user.role) {

        window.location.href = "/pages/auth/login.html";

        return;

    }

    if (user.role === "customer") {

        window.location.href = "/pages/customer/dashboard.html";

        return;

    }

    if (user.role === "barber") {

        window.location.href = "/pages/barber/dashboard.html";

        return;

    }

    logout();

    window.location.href = "/pages/auth/login.html";

}
