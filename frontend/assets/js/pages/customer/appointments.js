/**
 * FadesOnWheelz
 * Customer Appointment Management
 *
 * Responsibilities:
 * - Retrieve the logged-in customer's appointments.
 * - Separate upcoming appointments from appointment history.
 * - Display appointment information and statuses.
 * - Allow customers to cancel pending or confirmed appointments.
 */

import { apiClient } from "../../api/api-client.js";
import { API_ENDPOINTS } from "../../config/api-config.js";


// =========================================
// DOM ELEMENTS
// =========================================

const appointmentsLoading = document.getElementById(
    "appointmentsLoading"
);

const appointmentsError = document.getElementById(
    "appointmentsError"
);

const appointmentsErrorMessage = document.getElementById(
    "appointmentsErrorMessage"
);

const upcomingAppointmentsContainer = document.getElementById(
    "upcomingAppointmentsContainer"
);

const upcomingAppointmentsEmpty = document.getElementById(
    "upcomingAppointmentsEmpty"
);

const appointmentHistoryContainer = document.getElementById(
    "appointmentHistoryContainer"
);

const appointmentHistoryEmpty = document.getElementById(
    "appointmentHistoryEmpty"
);

const refreshAppointmentsButton = document.getElementById(
    "refreshAppointmentsButton"
);

const retryAppointmentsButton = document.getElementById(
    "retryAppointmentsButton"
);


// =========================================
// STATE
// =========================================

let appointments = [];

let isLoading = false;

const cancellationRequests = new Set();


// =========================================
// DATE AND TIME FORMATTING
// =========================================

/**
 * Convert an appointment date and time into
 * a JavaScript Date object using local time.
 */
function getAppointmentDateTime(appointment) {

    return new Date(
        `${appointment.appointment_date}T${appointment.start_time}`
    );

}


/**
 * Format an appointment date.
 */
function formatDate(dateValue) {

    const date = new Date(`${dateValue}T00:00:00`);

    if (Number.isNaN(date.getTime())) {
        return dateValue;
    }

    return new Intl.DateTimeFormat("en-ZA", {
        weekday: "long",
        day: "numeric",
        month: "long",
        year: "numeric"
    }).format(date);

}


/**
 * Format appointment time.
 */
function formatTime(timeValue) {

    if (!timeValue) {
        return "Not available";
    }

    const [hours, minutes] = timeValue.split(":");

    const date = new Date();

    date.setHours(
        Number(hours),
        Number(minutes),
        0,
        0
    );

    return new Intl.DateTimeFormat("en-ZA", {
        hour: "2-digit",
        minute: "2-digit",
        hour12: true
    }).format(date);

}


/**
 * Format monetary values in South African Rand.
 */
function formatPrice(price) {

    return new Intl.NumberFormat("en-ZA", {
        style: "currency",
        currency: "ZAR"
    }).format(Number(price));

}


// =========================================
// APPOINTMENT CLASSIFICATION
// =========================================

/**
 * Determine whether an appointment is upcoming.
 *
 * Only pending and confirmed appointments
 * scheduled in the future belong in this section.
 */
function isUpcomingAppointment(appointment) {

    const activeStatuses = [
        "pending",
        "confirmed"
    ];

    if (!activeStatuses.includes(appointment.status)) {
        return false;
    }

    return getAppointmentDateTime(appointment) > new Date();

}


/**
 * Sort appointments chronologically.
 */
function sortAppointments(list, descending = false) {

    return [...list].sort((a, b) => {

        const dateA = getAppointmentDateTime(a);
        const dateB = getAppointmentDateTime(b);

        return descending
            ? dateB - dateA
            : dateA - dateB;

    });

}


// =========================================
// STATUS DISPLAY
// =========================================

function getStatusDetails(status) {

    const statuses = {

        pending: {
            label: "Pending",
            className: "text-bg-warning"
        },

        confirmed: {
            label: "Confirmed",
            className: "text-bg-success"
        },

        completed: {
            label: "Completed",
            className: "text-bg-primary"
        },

        cancelled: {
            label: "Cancelled",
            className: "text-bg-secondary"
        }

    };

    return statuses[status] || {
        label: status || "Unknown",
        className: "text-bg-secondary"
    };

}


// =========================================
// DOM HELPERS
// =========================================

/**
 * Create an element and safely insert text.
 *
 * textContent is used instead of innerHTML
 * to prevent untrusted API data being interpreted
 * as HTML.
 */
function createElement(tag, className = "", text = "") {

    const element = document.createElement(tag);

    if (className) {
        element.className = className;
    }

    if (text !== "") {
        element.textContent = text;
    }

    return element;

}


/**
 * Create a detail row.
 */
function createDetailRow(label, value) {

    const row = createElement(
        "div",
        "mb-2"
    );

    const labelElement = createElement(
        "span",
        "text-muted small d-block",
        label
    );

    const valueElement = createElement(
        "span",
        "fw-medium",
        value || "Not provided"
    );

    row.append(
        labelElement,
        valueElement
    );

    return row;

}


// =========================================
// APPOINTMENT CARD
// =========================================

/**
 * Build an appointment card.
 */
function createAppointmentCard(appointment) {

    const card = createElement(
        "article",
        "appointment-item border rounded-3 p-3 mb-3"
    );

    const header = createElement(
        "div",
        "d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3"
    );

    const heading = createElement(
        "div"
    );

    const serviceName = createElement(
        "h5",
        "mb-1",
        appointment.service_name || "Grooming Service"
    );

    const appointmentId = createElement(
        "small",
        "text-muted",
        `Appointment #${appointment.id}`
    );

    heading.append(
        serviceName,
        appointmentId
    );

    const status = getStatusDetails(appointment.status);

    const statusBadge = createElement(
        "span",
        `badge ${status.className}`,
        status.label
    );

    header.append(
        heading,
        statusBadge
    );

    // Appointment details.
    const details = createElement(
        "div",
        "row g-3"
    );

    const dateColumn = createElement(
        "div",
        "col-12 col-md-6"
    );

    dateColumn.append(
        createDetailRow(
            "Appointment Date",
            formatDate(appointment.appointment_date)
        )
    );

    const timeColumn = createElement(
        "div",
        "col-12 col-md-6"
    );

    timeColumn.append(
        createDetailRow(
            "Appointment Time",
            `${formatTime(appointment.start_time)} - ${formatTime(appointment.end_time)}`
        )
    );

    const priceColumn = createElement(
        "div",
        "col-12 col-md-6"
    );

    priceColumn.append(
        createDetailRow(
            "Agreed Price",
            formatPrice(appointment.agreed_price)
        )
    );

    const durationColumn = createElement(
        "div",
        "col-12 col-md-6"
    );

    durationColumn.append(
        createDetailRow(
            "Duration",
            `${appointment.duration_minutes} minutes`
        )
    );

    details.append(
        dateColumn,
        timeColumn,
        priceColumn,
        durationColumn
    );

    card.append(
        header,
        details
    );

    // Service address.
    if (appointment.service_address) {

        card.append(
            createDetailRow(
                "Service Address",
                appointment.service_address
            )
        );

    }

    // Additional booking notes.
    if (appointment.notes) {

        card.append(
            createDetailRow(
                "Additional Notes",
                appointment.notes
            )
        );

    }

    // Cancellation button for eligible appointments.
    if (
        ["pending", "confirmed"].includes(appointment.status) &&
        isUpcomingAppointment(appointment)
    ) {

        const actions = createElement(
            "div",
            "d-flex justify-content-end mt-3"
        );

        const cancelButton = createElement(
            "button",
            "btn btn-outline-danger btn-sm",
            "Cancel Appointment"
        );

        cancelButton.type = "button";

        cancelButton.dataset.appointmentId =
            String(appointment.id);

        cancelButton.classList.add(
            "cancel-appointment-button"
        );

        cancelButton.setAttribute(
            "aria-label",
            `Cancel appointment ${appointment.id}`
        );

        const cancelIcon = createElement(
            "i",
            "bi bi-x-circle me-2"
        );

        cancelButton.prepend(cancelIcon);

        actions.append(cancelButton);

        card.append(actions);

    }

    return card;

}


// =========================================
// RENDER APPOINTMENTS
// =========================================

function renderAppointments() {

    upcomingAppointmentsContainer.replaceChildren();

    appointmentHistoryContainer.replaceChildren();

    const upcoming = sortAppointments(
        appointments.filter(isUpcomingAppointment)
    );

    const history = sortAppointments(
        appointments.filter(
            appointment => !isUpcomingAppointment(appointment)
        ),
        true
    );

    // Render upcoming appointments.
    upcoming.forEach(appointment => {

        upcomingAppointmentsContainer.append(
            createAppointmentCard(appointment)
        );

    });

    // Render appointment history.
    history.forEach(appointment => {

        appointmentHistoryContainer.append(
            createAppointmentCard(appointment)
        );

    });

    upcomingAppointmentsEmpty.hidden = upcoming.length > 0;

    appointmentHistoryEmpty.hidden = history.length > 0;

}


// =========================================
// FEEDBACK AND LOADING STATES
// =========================================

function showError(message) {

    appointmentsErrorMessage.textContent = message;

    appointmentsError.hidden = false;

}


function hideError() {

    appointmentsError.hidden = true;

    appointmentsErrorMessage.textContent =
        "Unable to load your appointments.";

}


function setLoading(loading) {

    isLoading = loading;

    appointmentsLoading.hidden = !loading;

    refreshAppointmentsButton.disabled = loading;

    retryAppointmentsButton.disabled = loading;

}


/**
 * Convert API errors into readable messages.
 */
function getErrorMessage(error) {

    const detail = error.data?.detail;

    if (Array.isArray(detail)) {

        return detail
            .map(item => item.msg || "Invalid request")
            .join(", ");

    }

    return (
        detail ||
        error.message ||
        "An unexpected error occurred."
    );

}


// =========================================
// LOAD CUSTOMER APPOINTMENTS
// =========================================

async function loadAppointments() {

    if (isLoading) {
        return;
    }

    setLoading(true);

    hideError();

    try {

        const response = await apiClient.get(
            API_ENDPOINTS.APPOINTMENTS.LIST_MINE
        );

        if (!Array.isArray(response)) {

            throw new Error(
                "The server returned an unexpected appointments response."
            );

        }

        appointments = response;

        renderAppointments();

    } catch (error) {

        console.error(
            "Unable to load customer appointments:",
            error
        );

        showError(
            getErrorMessage(error)
        );

    } finally {

        setLoading(false);

    }

}


// =========================================
// CANCEL APPOINTMENT
// =========================================

async function cancelAppointment(appointmentId, button) {

    if (cancellationRequests.has(appointmentId)) {
        return;
    }

    const appointment = appointments.find(
        item => Number(item.id) === appointmentId
    );

    if (!appointment) {
        return;
    }

    const confirmed = window.confirm(
        `Are you sure you want to cancel appointment #${appointmentId}?\n\n` +
        `${appointment.service_name}\n` +
        `${formatDate(appointment.appointment_date)} at ` +
        `${formatTime(appointment.start_time)}`
    );

    if (!confirmed) {
        return;
    }

    cancellationRequests.add(appointmentId);

    const originalButtonContent = button.innerHTML;

    button.disabled = true;

    button.textContent = "Cancelling...";

    try {

        await apiClient.patch(
            API_ENDPOINTS.APPOINTMENTS.CANCEL(appointmentId)
        );

        // Retrieve the latest appointment data.
        await loadAppointments();

        console.info(
            `Appointment #${appointmentId} successfully cancelled.`
        );

    } catch (error) {

        console.error(
            "Unable to cancel appointment:",
            error
        );

        window.alert(
            getErrorMessage(error)
        );

        button.disabled = false;

        button.innerHTML = originalButtonContent;

    } finally {

        cancellationRequests.delete(appointmentId);

    }

}


// =========================================
// EVENT LISTENERS
// =========================================

refreshAppointmentsButton.addEventListener(
    "click",
    loadAppointments
);

retryAppointmentsButton.addEventListener(
    "click",
    loadAppointments
);


// Event delegation for cancellation buttons.
upcomingAppointmentsContainer.addEventListener(
    "click",
    event => {

        const button = event.target.closest(
            ".cancel-appointment-button"
        );

        if (!button) {
            return;
        }

        const appointmentId = Number(
            button.dataset.appointmentId
        );

        if (!Number.isInteger(appointmentId) || appointmentId <= 0) {
            return;
        }

        cancelAppointment(
            appointmentId,
            button
        );

    }
);


// =========================================
// INITIALIZE
// =========================================

loadAppointments();
