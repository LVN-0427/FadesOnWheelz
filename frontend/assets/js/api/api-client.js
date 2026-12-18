/**
 * FadesOnWheelz
 * Shared API Client
 *
 * Handles communication between the frontend
 * and FastAPI backend.
 */

import { API_BASE_URL } from "../config/api-config.js";


/**
 * Retrieve the stored authentication token.
 */
function getAccessToken() {

    return sessionStorage.getItem("access_token");

}


/**
 * Build request headers.
 */
function buildHeaders(customHeaders = {}, requiresAuth = true) {

    const headers = {
        "Content-Type": "application/json",
        ...customHeaders
    };

    if (requiresAuth) {

        const token = getAccessToken();

        if (token) {
            headers.Authorization = `Bearer ${token}`;
        }

    }

    return headers;

}


/**
 * Handle API responses.
 */
async function handleResponse(response) {

    // HTTP 204 means the request succeeded with no response body.
    if (response.status === 204) {
        return null;
    }

    const contentType = response.headers.get("content-type");

    let responseData = null;

    if (contentType && contentType.includes("application/json")) {
        responseData = await response.json();
    }

    if (!response.ok) {

        const message =
            responseData?.detail ||
            responseData?.message ||
            `Request failed with status ${response.status}`;

        const error = new Error(message);

        error.status = response.status;
        error.data = responseData;

        throw error;

    }

    return responseData;

}

/**
 * Send an HTTP request.
 */
async function request(
    endpoint,
    method = "GET",
    body = null,
    options = {}
) {

    const {
        requiresAuth = true,
        headers = {}
    } = options;

    const requestOptions = {

        method,

        headers: buildHeaders(headers, requiresAuth)

    };

    if (body !== null) {

        requestOptions.body = JSON.stringify(body);

    }

    const response = await fetch(
        `${API_BASE_URL}${endpoint}`,
        requestOptions
    );

    return handleResponse(response);

}


/**
 * Public API methods.
 */
export const apiClient = Object.freeze({

    get(endpoint, options = {}) {

        return request(endpoint, "GET", null, options);

    },

    post(endpoint, body = null, options = {}) {

        return request(endpoint, "POST", body, options);

    },

    put(endpoint, body = null, options = {}) {

        return request(endpoint, "PUT", body, options);

    },

    patch(endpoint, body = null, options = {}) {

        return request(endpoint, "PATCH", body, options);

    },

    delete(endpoint, options = {}) {

        return request(endpoint, "DELETE", null, options);

    }

});
