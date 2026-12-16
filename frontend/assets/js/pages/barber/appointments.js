/**
 * FadesOnWheelz
 * Barber Appointments Controller
 *
 * Loads appointments, displays booking information,
 * filters appointments and manages appointment statuses.
 */

import { apiClient } from "../../api/api-client.js";
import { API_ENDPOINTS } from "../../config/api-config.js";


/* =========================================
   DOM ELEMENTS
========================================= */

const pendingCount = document.getElementById("pendingCount");
const confirmedCount = document.getElementById("confirmedCount");
const completedCount = document.getElementById("completedCount");
const totalRevenue = document.getElementById("totalRevenue");

const refreshButton = document.getElementById("refreshAppointmentsButton");
const statusFilter = document.getElementById("appointmentStatusFilter");

const loadingState = document.getElementById("appointmentsLoading");
const errorState = document.getElementById("appointmentsError");
const errorMessage = document.getElementById("appointmentsErrorMessage");
const retryButton = document.getElementById("retryAppointmentsButton");
const emptyState = document.getElementById("appointmentsEmpty");
const appointmentsList = document.getElementById("appointmentsList");


/* =========================================
   STATE
========================================= */

let appointments = [];
let isLoading = false;
let isUpdating = false;


/* =========================================
   FORMATTING HELPERS
========================================= */

const currencyFormatter = new Intl.NumberFormat("en-ZA", {
    style: "currency",
    currency: "ZAR"
});


function formatCurrency(amount) {
    return currencyFormatter.format(Number(amount) || 0);
}


function formatDate(dateValue) {

    if (!dateValue) {
        return "Date unavailable";
    }

    // Avoid timezone shifts when parsing date-only values.
    const date = new Date(`${dateValue}T00:00:00`);

    if (Number.isNaN(date.getTime())) {
        return "Invalid date";
    }

    return date.toLocaleDateString("en-ZA", {
        weekday: "short",
        day: "numeric",
        month: "short",
        year: "numeric"
    });

}


function formatTime(timeValue) {

    if (!timeValue) {
        return "Time unavailable";
    }

    return String(timeValue).slice(0, 5);

}


function capitalize(value) {

    if (!value) {
        return "";
    }

    return value.charAt(0).toUpperCase() + value.slice(1);

}


function escapeHTML(value) {

    return String(value ?? "").replace(/[&<>"']/g, character => {

        const entities = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        };

        return entities[character];

    });

}


/* =========================================
   ERROR HANDLING
========================================= */

function getErrorMessage(error) {

    const detail = error?.data?.detail;

    if (typeof detail === "string") {
        return detail;
    }

    if (Array.isArray(detail)) {
        return detail
            .map(item => item.msg || "Invalid request")
            .join(", ");
    }

    return error?.message || "An unexpected error occurred.";

}


function showError(message) {

    errorMessage.textContent = message;
    errorState.hidden = false;

}


function hideError() {

    errorState.hidden = true;

}


/* =========================================
   APPOINTMENT STATISTICS
========================================= */

function updateStatistics() {

    const pending = appointments.filter(
        appointment => appointment.status === "pending"
    ).length;

    const confirmed = appointments.filter(
        appointment => appointment.status === "confirmed"
    ).length;

    const completed = appointments.filter(
        appointment => appointment.status === "completed"
    ).length;

    const revenue = appointments
        .filter(appointment => appointment.status === "completed")
        .reduce((total, appointment) => {
            return total + (Number(appointment.agreed_price) || 0);
        }, 0);

    pendingCount.textContent = pending;
    confirmedCount.textContent = confirmed;
    completedCount.textContent = completed;
    totalRevenue.textContent = formatCurrency(revenue);

}


/* =========================================
   APPOINTMENT ACTION BUTTONS
========================================= */

function renderActions(appointment) {

    const id = Number(appointment.id);

    if (appointment.status === "pending") {

        return `
            <div class="appointment-actions">

                <button
                    type="button"
                    class="btn btn-sm btn-success"
                    data-action="confirm"
                    data-id="${id}"
                >
                    <i class="bi bi-check-circle me-1"></i>
                    Confirm
                </button>

                <button
                    type="button"
                    class="btn btn-sm btn-outline-danger"
                    data-action="cancel"
                    data-id="${id}"
                >
                    <i class="bi bi-x-circle me-1"></i>
                    Cancel
                </button>

            </div>
        `;

    }

    if (appointment.status === "confirmed") {

        return `
            <div class="appointment-actions">

                <button
                    type="button"
                    class="btn btn-sm btn-primary"
                    data-action="complete"
                    data-id="${id}"
                >
                    <i class="bi bi-check2-all me-1"></i>
                    Mark Completed
                </button>

                <button
                    type="button"
                    class="btn btn-sm btn-outline-danger"
                    data-action="cancel"
                    data-id="${id}"
                >
                    <i class="bi bi-x-circle me-1"></i>
                    Cancel
                </button>

            </div>
        `;

    }

    return "";

}


/* =========================================
   APPOINTMENT CARD
========================================= */

function renderAppointment(appointment) {

    const customerName = escapeHTML(
        appointment.customer_name || "Unknown Customer"
    );

    const serviceName = escapeHTML(
        appointment.service_name || "Service unavailable"
    );

    const address = escapeHTML(
        appointment.service_address || "Address not provided"
    );

    const notes = appointment.notes
        ? `
            <div class="appointment-notes">
                <strong>
                    <i class="bi bi-chat-left-text me-1"></i>
                    Customer Notes
                </strong>
                <p class="mb-0">${escapeHTML(appointment.notes)}</p>
            </div>
        `
        : "";

    const status = escapeHTML(appointment.status || "unknown");

    return `
        <article class="appointment-card">

            <div class="appointment-card-header">

                <div>
                    <h4 class="appointment-customer">
                        ${customerName}
                    </h4>

                    <p class="appointment-service">
                        ${serviceName}
                    </p>
                </div>

                <span class="appointment-status ${status}">
                    ${capitalize(status)}
                </span>

            </div>

            <div class="appointment-details">

                <div class="appointment-detail">
                    <i class="bi bi-calendar3 appointment-detail-icon"></i>

                    <div>
                        <span class="appointment-detail-label">Date</span>
                        <span class="appointment-detail-value">
                            ${formatDate(appointment.appointment_date)}
                        </span>
                    </div>
                </div>

                <div class="appointment-detail">
                    <i class="bi bi-clock appointment-detail-icon"></i>

                    <div>
                        <span class="appointment-detail-label">Time</span>
                        <span class="appointment-detail-value">
                            ${formatTime(appointment.start_time)}
                            -
                            ${formatTime(appointment.end_time)}
                        </span>
                    </div>
                </div>

                <div class="appointment-detail">
                    <i class="bi bi-cash appointment-detail-icon"></i>

                    <div>
                        <span class="appointment-detail-label">Agreed Price</span>
                        <span class="appointment-detail-value">
                            ${formatCurrency(appointment.agreed_price)}
                        </span>
                    </div>
                </div>

                <div class="appointment-detail">
                    <i class="bi bi-geo-alt appointment-detail-icon"></i>

                    <div>
                        <span class="appointment-detail-label">Service Address</span>
                        <span class="appointment-detail-value">
                            ${address}
                        </span>
                    </div>
                </div>

            </div>

            ${notes}

            ${renderActions(appointment)}

        </article>
    `;

}


/* =========================================
   FILTER APPOINTMENTS
========================================= */

function getFilteredAppointments() {

    const selectedStatus = statusFilter.value;

    if (selectedStatus === "all") {
        return appointments;
    }

    return appointments.filter(
        appointment => appointment.status === selectedStatus
    );

}


/* =========================================
   DISPLAY APPOINTMENTS
========================================= */

function renderAppointments() {

    const filteredAppointments = getFilteredAppointments();

    appointmentsList.innerHTML = "";

    if (filteredAppointments.length === 0) {

        emptyState.hidden = false;

        return;

    }

    emptyState.hidden = true;

    appointmentsList.innerHTML = filteredAppointments
        .map(renderAppointment)
        .join("");

}


/* =========================================
   LOAD APPOINTMENTS
========================================= */

async function loadAppointments() {

    if (isLoading || isUpdating) {
        return;
    }

    isLoading = true;

    loadingState.hidden = false;
    emptyState.hidden = true;
    appointmentsList.innerHTML = "";

    hideError();

    try {

        const response = await apiClient.get(
            API_ENDPOINTS.APPOINTMENTS.LIST_ALL
        );

        if (!Array.isArray(response)) {
            throw new Error("The appointments response is invalid.");
        }

        appointments = response;

        // Update statistics using all appointments.
        updateStatistics();

        // Render the appointments using the active filter.
        renderAppointments();

        console.log(
            `Loaded ${appointments.length} barber appointment(s).`
        );

    } catch (error) {

        console.error("Unable to load barber appointments:", error);

        showError(
            `Unable to load appointments: ${getErrorMessage(error)}`
        );

    } finally {

        isLoading = false;
        loadingState.hidden = true;

    }

}


/* =========================================
   UPDATE APPOINTMENT STATUS
========================================= */

async function updateAppointmentStatus(appointmentId, newStatus) {

    if (isUpdating || isLoading) {
        return;
    }

    const appointment = appointments.find(
        item => Number(item.id) === appointmentId
    );

    if (!appointment) {
        return;
    }

    const actionMessages = {
        confirmed: "confirm this appointment",
        completed: "mark this appointment as completed",
        cancelled: "cancel this appointment"
    };

    const message = actionMessages[newStatus];

    if (!message) {
        return;
    }

    // Require confirmation before cancellation.
    if (
        newStatus === "cancelled" &&
        !window.confirm("Are you sure you want to cancel this appointment?")
    ) {
        return;
    }

    isUpdating = true;

    const actionButtons = appointmentsList.querySelectorAll(
        `button[data-id="${appointmentId}"]`
    );

    actionButtons.forEach(button => {
        button.disabled = true;
    });

    hideError();

    try {

        await apiClient.patch(
            API_ENDPOINTS.APPOINTMENTS.UPDATE_STATUS(appointmentId),
            {
                status: newStatus
            }
        );

        console.log(
            `Appointment #${appointmentId} successfully ${newStatus}.`
        );

        // Reload appointments and refresh statistics.
        isUpdating = false;

        await loadAppointments();

    } catch (error) {

        console.error("Unable to update appointment:", error);

        showError(
            `Unable to ${message}: ${getErrorMessage(error)}`
        );

        actionButtons.forEach(button => {
            button.disabled = false;
        });

    } finally {

        isUpdating = false;

    }

}


/* =========================================
   EVENT LISTENERS
========================================= */

function initializeAppointmentEvents() {

    refreshButton.addEventListener("click", loadAppointments);

    retryButton.addEventListener("click", loadAppointments);

    statusFilter.addEventListener("change", renderAppointments);

    // Event delegation for dynamically generated action buttons.
    appointmentsList.addEventListener("click", event => {

        const button = event.target.closest("button[data-action]");

        if (!button || isUpdating || isLoading) {
            return;
        }

        const appointmentId = Number(button.dataset.id);
        const action = button.dataset.action;

        const statusMap = {
            confirm: "confirmed",
            complete: "completed",
            cancel: "cancelled"
        };

        const newStatus = statusMap[action];

        if (!appointmentId || !newStatus) {
            return;
        }

        updateAppointmentStatus(appointmentId, newStatus);

    });

}


/* =========================================
   INITIALIZATION
========================================= */

export function initializeAppointments() {

    initializeAppointmentEvents();

    loadAppointments();

    console.log("FadesOnWheelz appointment controller initialized.");

}
