/**
 * FadesOnWheelz
 * Customer Appointment Booking Controller
 *
 * Handles appointment dates, available time slots,
 * booking validation and appointment submission.
 */

import { apiClient } from "../../api/api-client.js";
import { API_ENDPOINTS } from "../../config/api-config.js";


/* =========================================
   DOM ELEMENTS
========================================= */

const bookingSection = document.getElementById("booking");
const bookingForm = document.getElementById("bookingForm");

const startBookingButton = document.getElementById(
    "startBookingButton"
);

const cancelBookingButton = document.getElementById(
    "cancelBookingButton"
);

const appointmentDateInput = document.getElementById(
    "appointmentDate"
);

const selectedStartTimeInput = document.getElementById(
    "selectedStartTime"
);

const serviceAddressInput = document.getElementById(
    "serviceAddress"
);

const bookingNotesInput = document.getElementById(
    "bookingNotes"
);

const bookingServiceName = document.getElementById(
    "bookingServiceName"
);

const bookingServiceDetails = document.getElementById(
    "bookingServiceDetails"
);

const slotsLoading = document.getElementById("slotsLoading");
const slotsError = document.getElementById("slotsError");
const slotsEmpty = document.getElementById("slotsEmpty");
const availableSlots = document.getElementById("availableSlots");

const bookingFeedback = document.getElementById(
    "bookingFeedback"
);

const confirmBookingButton = document.getElementById(
    "confirmBookingButton"
);


/* =========================================
   STATE
========================================= */

let selectedService = null;
let selectedTimeSlot = null;
let bookingSubmitted = false;

let slotsRequestNumber = 0;


/* =========================================
   HELPERS
========================================= */

/**
 * Return today's date in local calendar format.
 */
function getLocalDateString() {

    const now = new Date();

    const year = now.getFullYear();

    const month = String(
        now.getMonth() + 1
    ).padStart(2, "0");

    const day = String(
        now.getDate()
    ).padStart(2, "0");

    return `${year}-${month}-${day}`;

}


/**
 * Format currency as South African Rand.
 */
function formatPrice(price) {

    return new Intl.NumberFormat("en-ZA", {
        style: "currency",
        currency: "ZAR"
    }).format(Number(price));

}


/**
 * Format service duration.
 */
function formatDuration(minutes) {

    const hours = Math.floor(minutes / 60);
    const remainingMinutes = minutes % 60;

    if (hours === 0) {
        return `${remainingMinutes} minutes`;
    }

    if (remainingMinutes === 0) {
        return `${hours} hour${hours > 1 ? "s" : ""}`;
    }

    return `${hours} hr ${remainingMinutes} min`;

}


/**
 * Format backend errors into readable messages.
 */
function getErrorMessage(error) {

    const detail = error?.data?.detail;

    if (Array.isArray(detail)) {

        return detail
            .map(item => item.msg || "Invalid input")
            .join(", ");

    }

    if (typeof detail === "string") {
        return detail;
    }

    return error?.message ||
        "Something went wrong. Please try again.";

}


/* =========================================
   BOOKING FEEDBACK
========================================= */

/**
 * Display booking feedback.
 */
function showBookingFeedback(message, type = "danger") {

    bookingFeedback.textContent = message;

    bookingFeedback.className = `alert alert-${type}`;

    bookingFeedback.hidden = false;

}


/**
 * Clear booking feedback.
 */
function clearBookingFeedback() {

    bookingFeedback.hidden = true;
    bookingFeedback.textContent = "";

}


/* =========================================
   SERVICE RESTORATION
========================================= */

/**
 * Restore the selected service from session storage.
 */
function restoreSelectedService() {

    try {

        const storedService = sessionStorage.getItem(
            "selected_service"
        );

        if (!storedService) {
            return null;
        }

        const service = JSON.parse(storedService);

        if (
            !service ||
            !Number.isInteger(Number(service.id)) ||
            Number(service.id) <= 0 ||
            service.is_active !== true
        ) {
            return null;
        }

        return service;

    } catch (error) {

        console.error(
            "Unable to restore selected service:",
            error
        );

        return null;

    }

}


/**
 * Update the selected service summary.
 */
function updateSelectedServiceUI() {

    bookingServiceName.textContent = selectedService.name;

    bookingServiceDetails.textContent =
        `${formatPrice(selectedService.price)} · ` +
        `${formatDuration(selectedService.duration_minutes)}`;

}


/* =========================================
   TIME SLOT UI
========================================= */

/**
 * Reset available time slots.
 */
function resetTimeSlots() {

    selectedTimeSlot = null;

    selectedStartTimeInput.value = "";

    availableSlots.innerHTML = "";

    slotsLoading.hidden = true;
    slotsError.hidden = true;
    slotsEmpty.hidden = true;

    confirmBookingButton.disabled = true;

}


/**
 * Display available time slots.
 */
function renderTimeSlots(slots) {

    availableSlots.innerHTML = "";

    if (!slots.length) {

        slotsEmpty.hidden = false;

        return;

    }

    slotsEmpty.hidden = true;

    slots.forEach(slot => {

        const button = document.createElement("button");

        button.type = "button";

        button.className = "booking-slot";

        button.textContent = slot.start_time;

        button.dataset.startTime = slot.start_time;

        button.setAttribute(
            "aria-pressed",
            "false"
        );

        button.addEventListener("click", () => {

            selectTimeSlot(slot, button);

        });

        availableSlots.appendChild(button);

    });

}


/**
 * Select an appointment time.
 */
function selectTimeSlot(slot, selectedButton) {

    selectedTimeSlot = slot;

    selectedStartTimeInput.value = slot.start_time;

    const buttons = availableSlots.querySelectorAll(
        ".booking-slot"
    );

    buttons.forEach(button => {

        const isSelected = button === selectedButton;

        button.classList.toggle(
            "selected",
            isSelected
        );

        button.setAttribute(
            "aria-pressed",
            String(isSelected)
        );

    });

    confirmBookingButton.disabled = false;

    clearBookingFeedback();

}


/* =========================================
   AVAILABLE SLOTS API
========================================= */

/**
 * Retrieve available times for the selected service and date.
 */
async function loadAvailableSlots() {

    const requestNumber = ++slotsRequestNumber;

    const appointmentDate = appointmentDateInput.value;

    resetTimeSlots();

    clearBookingFeedback();

    if (!appointmentDate || !selectedService) {
        return;
    }

    if (appointmentDate < getLocalDateString()) {

        slotsError.textContent =
            "Please select today or a future date.";

        slotsError.hidden = false;

        return;

    }

    slotsLoading.hidden = false;

    try {

        const query = new URLSearchParams({

            service_id: String(selectedService.id),

            appointment_date: appointmentDate

        });

        const slots = await apiClient.get(
            `${API_ENDPOINTS.APPOINTMENTS.AVAILABLE_SLOTS}?${query}`,
            {
                requiresAuth: false
            }
        );

        // Ignore outdated responses when dates change quickly.
        if (requestNumber !== slotsRequestNumber) {
            return;
        }

        if (!Array.isArray(slots)) {

            throw new Error(
                "The server returned an unexpected availability response."
            );

        }

        renderTimeSlots(slots);

    } catch (error) {

        if (requestNumber !== slotsRequestNumber) {
            return;
        }

        console.error(
            "Unable to load available appointment times:",
            error
        );

        slotsError.textContent = getErrorMessage(error);

        slotsError.hidden = false;

    } finally {

        if (requestNumber === slotsRequestNumber) {
            slotsLoading.hidden = true;
        }

    }

}


/* =========================================
   BOOKING FORM
========================================= */

/**
 * Open the appointment booking section.
 */
function openBookingSection() {

    selectedService = restoreSelectedService();

    if (!selectedService) {

        showBookingFeedback(
            "Please select an active service before continuing."
        );

        return;

    }

    updateSelectedServiceUI();

    bookingSection.hidden = false;

    bookingSection.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });

}


/**
 * Close the appointment booking section.
 */
function closeBookingSection() {

    bookingSection.hidden = true;

    bookingForm.reset();

    resetTimeSlots();

    clearBookingFeedback();

    appointmentDateInput.value = "";

    document.getElementById("services").scrollIntoView({
        behavior: "smooth",
        block: "start"
    });

}


/**
 * Submit the appointment booking.
 */
async function submitBooking(event) {

    event.preventDefault();

    clearBookingFeedback();

    if (bookingSubmitted) {
        return;
    }

    // Check that the customer is authenticated.
    const accessToken = sessionStorage.getItem("access_token");

    if (!accessToken) {

        showBookingFeedback(
            "Your session has expired. Please sign in again before booking."
        );

        return;

    }

    selectedService = restoreSelectedService();

    if (!selectedService) {

        showBookingFeedback(
            "Your selected service could not be found. Please select a service again."
        );

        return;

    }

    if (!selectedTimeSlot) {

        showBookingFeedback(
            "Please select an available appointment time."
        );

        return;

    }

    const appointmentDate = appointmentDateInput.value;

    if (
        !appointmentDate ||
        appointmentDate < getLocalDateString()
    ) {

        showBookingFeedback(
            "Please select a valid appointment date."
        );

        return;

    }

    const bookingData = {

        service_id: Number(selectedService.id),

        appointment_date: appointmentDate,

        start_time: selectedTimeSlot.start_time,

        service_address: serviceAddressInput.value.trim(),

        notes: bookingNotesInput.value.trim() || null

    };

    if (bookingData.service_address.length < 5) {

        showBookingFeedback(
            "Please enter a valid service address."
        );

        serviceAddressInput.focus();

        return;

    }

    // Prevent duplicate submissions.
    bookingSubmitted = true;

    confirmBookingButton.disabled = true;

    confirmBookingButton.innerHTML = `
        <span
            class="spinner-border spinner-border-sm me-2"
            aria-hidden="true"
        ></span>
        Booking...
    `;

    try {

        const appointment = await apiClient.post(
            API_ENDPOINTS.APPOINTMENTS.CREATE,
            bookingData
        );

        showBookingFeedback(
            `Appointment #${appointment.id} successfully booked! ` +
            `Your booking is currently ${appointment.status}.`,
            "success"
        );

        // Clear the selected service after successful booking.
        sessionStorage.removeItem("selected_service");

        selectedService = null;
        selectedTimeSlot = null;

        selectedStartTimeInput.value = "";

        availableSlots.innerHTML = "";

        slotsEmpty.hidden = true;

        // Prevent another submission of the same form.
        bookingForm.querySelectorAll(
            "input, textarea"
        ).forEach(field => {
            field.disabled = true;
        });

        // Display a proper success state.
        confirmBookingButton.disabled = true;

        confirmBookingButton.innerHTML = `
            <i class="bi bi-check-circle-fill me-2"></i>
            Appointment Requested
        `;

    } catch (error) {

        console.error(
            "Unable to create appointment:",
            error
        );

        bookingSubmitted = false;

        showBookingFeedback(
            getErrorMessage(error)
        );

        // Refresh availability in case another customer
        // booked the selected time.
        await loadAvailableSlots();

    } finally {

        if (!bookingSubmitted) {

            confirmBookingButton.disabled = !selectedTimeSlot;

            confirmBookingButton.innerHTML = `
                <i class="bi bi-check-circle me-2"></i>
                Confirm Appointment
            `;

        }

    }

}


/* =========================================
   EVENT LISTENERS
========================================= */

// Continue to booking.
startBookingButton.addEventListener(
    "click",
    openBookingSection
);


// Date changes.
appointmentDateInput.addEventListener(
    "change",
    loadAvailableSlots
);


// Cancel booking.
cancelBookingButton.addEventListener(
    "click",
    closeBookingSection
);


// Form submission.
bookingForm.addEventListener(
    "submit",
    submitBooking
);


/* =========================================
   INITIALIZATION
========================================= */

// Prevent selecting dates in the past.
appointmentDateInput.min = getLocalDateString();

console.log(
    "FadesOnWheelz booking controller initialized."
);
