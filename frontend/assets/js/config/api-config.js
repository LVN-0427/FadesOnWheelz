/**
 * FadesOnWheelz
 * Frontend API Configuration
 *
 * Central configuration for backend API communication.
 */

// Base URL for the FastAPI backend.
export const API_BASE_URL = "/api/v1";

// API endpoint definitions.
export const API_ENDPOINTS = Object.freeze({

    AUTH: {
        REGISTER: "/auth/register",
        LOGIN: "/auth/login",
        ME: "/auth/me"
    },

    SERVICES: {
        LIST: "/services/",
        DETAIL: (serviceId) => `/services/${serviceId}`
    },

    APPOINTMENTS: {
        AVAILABLE_SLOTS: "/appointments/available-slots",
        CREATE: "/appointments/"
    }

});
