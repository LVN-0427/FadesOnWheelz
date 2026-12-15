/**
 * FadesOnWheelz
 * Customer Services Controller
 *
 * Retrieves and displays active barber services.
 * Allows customers to select a service for booking.
 */

import { apiClient } from "../../api/api-client.js";
import { API_ENDPOINTS } from "../../config/api-config.js";


/* =========================================
   DOM ELEMENTS
========================================= */

const servicesLoading = document.getElementById("servicesLoading");
const servicesError = document.getElementById("servicesError");
const servicesErrorMessage = document.getElementById("servicesErrorMessage");
const servicesEmpty = document.getElementById("servicesEmpty");
const servicesContainer = document.getElementById("servicesContainer");

const retryServicesButton = document.getElementById("retryServicesButton");

const selectedServiceFeedback = document.getElementById(
    "selectedServiceFeedback"
);

const selectedServiceMessage = document.getElementById(
    "selectedServiceMessage"
);


/* =========================================
   STATE
========================================= */

let availableServices = [];
let selectedService = null;


/* =========================================
   FORMATTING HELPERS
========================================= */

/**
 * Escape HTML to prevent unsafe markup injection.
 */
function escapeHTML(value) {

    return String(value ?? "").replace(/[&<>"']/g, character => {

        const entities = {
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        };

        return entities[character];

    });

}


/**
 * Format service price as South African Rand.
 */
function formatPrice(price) {

    return new Intl.NumberFormat("en-ZA", {

        style: "currency",
        currency: "ZAR"

    }).format(Number(price));

}


/**
 * Format duration into hours and minutes.
 */
function formatDuration(minutes) {

    const hours = Math.floor(minutes / 60);
    const remainingMinutes = minutes % 60;

    if (hours === 0) {
        return `${remainingMinutes} min`;
    }

    if (remainingMinutes === 0) {
        return `${hours} hr`;
    }

    return `${hours} hr ${remainingMinutes} min`;

}


/* =========================================
   UI STATE
========================================= */

/**
 * Display loading state.
 */
function showLoading() {

    servicesLoading.hidden = false;
    servicesError.hidden = true;
    servicesEmpty.hidden = true;
    servicesContainer.hidden = true;

}


/**
 * Display an error message.
 */
function showError(message) {

    servicesLoading.hidden = true;
    servicesError.hidden = false;
    servicesEmpty.hidden = true;
    servicesContainer.hidden = true;

    servicesErrorMessage.textContent = message;

}


/**
 * Display empty state.
 */
function showEmptyState() {

    servicesLoading.hidden = true;
    servicesError.hidden = true;
    servicesEmpty.hidden = false;
    servicesContainer.hidden = true;

}


/* =========================================
   SERVICE SELECTION
========================================= */

/**
 * Restore a previously selected service.
 */
function restoreSelectedService() {

    try {

        const storedService = sessionStorage.getItem("selected_service");

        if (!storedService) {
            return;
        }

        const parsedService = JSON.parse(storedService);

        selectedService = availableServices.find(
            service => service.id === parsedService.id
        ) || null;

    } catch (error) {

        console.error("Unable to restore selected service:", error);

        sessionStorage.removeItem("selected_service");

    }

}


/**
 * Select a service.
 */
function selectService(serviceId) {

    const service = availableServices.find(
        item => item.id === serviceId
    );

    if (!service) {
        return;
    }

    selectedService = service;

    sessionStorage.setItem(
        "selected_service",
        JSON.stringify(service)
    );

    updateSelectedServiceUI();

}


/**
 * Update selected service feedback and buttons.
 */
function updateSelectedServiceUI() {

    if (!selectedService) {

        selectedServiceFeedback.hidden = true;

        return;

    }

    selectedServiceFeedback.hidden = false;

    selectedServiceMessage.textContent =
        `${selectedService.name} selected`;

    const buttons = servicesContainer.querySelectorAll(
        "[data-service-id]"
    );

    buttons.forEach(button => {

        const serviceId = Number(button.dataset.serviceId);

        const isSelected = serviceId === selectedService.id;

        button.classList.toggle("selected", isSelected);

        button.innerHTML = isSelected
            ? '<i class="bi bi-check-circle-fill me-2"></i>Selected'
            : '<i class="bi bi-calendar-plus me-2"></i>Choose Service';

        button.setAttribute(
            "aria-pressed",
            String(isSelected)
        );

    });

}


/* =========================================
   SERVICE CARDS
========================================= */

/**
 * Generate the HTML for an individual service.
 */
function createServiceCard(service) {

    const description = service.description ||
        "Professional grooming service.";

    return `

        <div class="col-12 col-md-6 col-xl-4">

            <article class="service-card">

                <div class="service-card-icon">
                    <i class="bi bi-scissors"></i>
                </div>

                <div class="service-card-content">

                    <h4 class="service-card-title">
                        ${escapeHTML(service.name)}
                    </h4>

                    <p class="service-card-description">
                        ${escapeHTML(description)}
                    </p>

                </div>

                <div class="service-card-details">

                    <div class="service-card-price">
                        ${escapeHTML(formatPrice(service.price))}
                    </div>

                    <div class="service-card-duration">
                        <i class="bi bi-clock"></i>

                        ${escapeHTML(
                            formatDuration(service.duration_minutes)
                        )}
                    </div>

                </div>

                <button
                    type="button"
                    class="btn service-select-button"
                    data-service-id="${Number(service.id)}"
                    aria-pressed="false"
                >
                    <i class="bi bi-calendar-plus me-2"></i>
                    Choose Service
                </button>

            </article>

        </div>

    `;

}


/**
 * Render all available services.
 */
function renderServices() {

    if (!availableServices.length) {

        showEmptyState();

        return;

    }

    servicesContainer.innerHTML = availableServices
        .map(createServiceCard)
        .join("");

    servicesLoading.hidden = true;
    servicesError.hidden = true;
    servicesEmpty.hidden = true;
    servicesContainer.hidden = false;

    updateSelectedServiceUI();

}


/* =========================================
   API INTEGRATION
========================================= */

/**
 * Retrieve active services from the backend.
 */
async function loadServices() {

    showLoading();

    try {

        const services = await apiClient.get(
            API_ENDPOINTS.SERVICES.LIST,
            {
                requiresAuth: false
            }
        );

        if (!Array.isArray(services)) {

            throw new Error(
                "The server returned an unexpected services response."
            );

        }

        availableServices = services.filter(
            service => service.is_active === true
        );

        restoreSelectedService();

        renderServices();

    } catch (error) {

        console.error("Unable to load services:", error);

        showError(
            error.message ||
            "Unable to load available services. Please try again."
        );

    }

}


/* =========================================
   EVENT LISTENERS
========================================= */

/**
 * Handle service selection using event delegation.
 */
servicesContainer.addEventListener("click", event => {

    const button = event.target.closest("[data-service-id]");

    if (!button) {
        return;
    }

    const serviceId = Number(button.dataset.serviceId);

    selectService(serviceId);

});


/**
 * Retry service loading.
 */
retryServicesButton.addEventListener("click", loadServices);


/* =========================================
   INITIALIZATION
========================================= */

loadServices();
