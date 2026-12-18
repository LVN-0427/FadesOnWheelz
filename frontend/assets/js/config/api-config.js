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
        CREATE: "/appointments/",
        // Customer appointments
        LIST_MINE: "/appointments/me",
        CANCEL: (appointmentId) =>
            `/appointments/${appointmentId}/cancel`,
        // Barber appointments
        LIST_ALL: "/appointments/",
        UPDATE_STATUS: (appointmentId) =>
            `/appointments/${appointmentId}/status`
    },

    AVAILABILITY: {
        LIST_PUBLIC: "/barber-availability/",
        LIST_MANAGE: "/barber-availability/manage",
        CREATE: "/barber-availability/",
        UPDATE: (availabilityId) =>
            `/barber-availability/${availabilityId}`,
        DELETE: (availabilityId) =>
            `/barber-availability/${availabilityId}`
    },
});