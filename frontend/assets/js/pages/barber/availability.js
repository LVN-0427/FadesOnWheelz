
/**
 * FadesOnWheelz
 * Barber Availability Controller
 */

import { apiClient } from "../../api/api-client.js";
import { API_ENDPOINTS } from "../../config/api-config.js";

const DAY_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
];

const elements = {
    loading: document.getElementById("availabilityLoading"),
    error: document.getElementById("availabilityError"),
    errorMessage: document.getElementById("availabilityErrorMessage"),
    empty: document.getElementById("availabilityEmpty"),
    schedule: document.getElementById("availabilitySchedule"),
    refreshButton: document.getElementById("refreshAvailabilityButton"),
    retryButton: document.getElementById("retryAvailabilityButton"),
    addButton: document.getElementById("addAvailabilityButton")
};

let availabilityRecords = [];
let availabilityModal = null;
let modalElement = null;
let editingRecordId = null;

let deleteConfirmationModal = null;
let deletingRecordId = null;

function setVisible(element, visible) {
    if (element) {
        element.hidden = !visible;
    }
}

function formatTime(time) {
    if (!time) {
        return "--:--";
    }

    const [hours, minutes] = String(time).split(":");
    const hour = Number(hours);

    if (Number.isNaN(hour)) {
        return time;
    }

    const period = hour >= 12 ? "PM" : "AM";
    const formattedHour = hour % 12 || 12;

    return `${formattedHour}:${minutes} ${period}`;
}

function createAvailabilityModal() {
    if (document.getElementById("availabilityModal")) {
        return;
    }

    modalElement = document.createElement("div");
    modalElement.id = "availabilityModal";
    modalElement.className = "modal fade";
    modalElement.tabIndex = -1;
    modalElement.setAttribute("aria-hidden", "true");

    const dayOptions = DAY_NAMES.map((day, index) =>
        `<option value="${index}">${day}</option>`
    ).join("");

    modalElement.innerHTML = `
        <div class="modal-dialog modal-dialog-centered">
            <div class="modal-content">

                <form id="availabilityForm">

                    <div class="modal-header">
                        <h5 class="modal-title" id="availabilityModalTitle">
                            Add Working Hours
                        </h5>

                        <button
                            type="button"
                            class="btn-close"
                            data-bs-dismiss="modal"
                            aria-label="Close"
                        ></button>
                    </div>

                    <div class="modal-body">

                        <div
                            id="availabilityFormError"
                            class="alert alert-danger"
                            hidden
                        ></div>

                        <div class="mb-3">
                            <label
                                for="availabilityDay"
                                class="form-label"
                            >
                                Day of the week
                            </label>

                            <select
                                id="availabilityDay"
                                class="form-select"
                                required
                            >
                                ${dayOptions}
                            </select>
                        </div>

                        <div class="row g-3 mb-3">

                            <div class="col-6">
                                <label
                                    for="availabilityStartTime"
                                    class="form-label"
                                >
                                    Start time
                                </label>

                                <input
                                    type="time"
                                    id="availabilityStartTime"
                                    class="form-control"
                                    required
                                >
                            </div>

                            <div class="col-6">
                                <label
                                    for="availabilityEndTime"
                                    class="form-label"
                                >
                                    End time
                                </label>

                                <input
                                    type="time"
                                    id="availabilityEndTime"
                                    class="form-control"
                                    required
                                >
                            </div>

                        </div>

                        <div class="form-check">
                            <input
                                type="checkbox"
                                id="availabilityIsAvailable"
                                class="form-check-input"
                                checked
                            >

                            <label
                                for="availabilityIsAvailable"
                                class="form-check-label"
                            >
                                Available for customer bookings
                            </label>
                        </div>

                        <small class="text-muted d-block mt-2">
                            Uncheck this option to keep the period configured
                            but prevent customers from booking during it.
                        </small>

                    </div>

                    <div class="modal-footer">

                        <button
                            type="button"
                            class="btn btn-outline-secondary"
                            data-bs-dismiss="modal"
                        >
                            Cancel
                        </button>

                        <button
                            type="submit"
                            id="saveAvailabilityButton"
                            class="btn btn-primary"
                        >
                            Save Working Hours
                        </button>

                    </div>

                </form>

            </div>
        </div>
    `;

    document.body.appendChild(modalElement);

    availabilityModal = new bootstrap.Modal(modalElement);

    document.getElementById("availabilityForm").addEventListener(
        "submit",
        handleAvailabilitySubmit
    );

    modalElement.addEventListener("hidden.bs.modal", resetModal);
}

function createDeleteConfirmationModal() {
    const existingModal = document.getElementById(
        "deleteAvailabilityModal"
    );

    if (existingModal) {
        return;
    }

    const deleteModalElement = document.createElement("div");

    deleteModalElement.id = "deleteAvailabilityModal";
    deleteModalElement.className = "modal fade";
    deleteModalElement.tabIndex = -1;
    deleteModalElement.setAttribute("aria-hidden", "true");

    deleteModalElement.innerHTML = `
        <div class="modal-dialog modal-dialog-centered">
            <div class="modal-content">

                <div class="modal-header">
                    <h5 class="modal-title">
                        Delete Working Hours
                    </h5>

                    <button
                        type="button"
                        class="btn-close"
                        data-bs-dismiss="modal"
                        aria-label="Close"
                    ></button>
                </div>

                <div class="modal-body">

                    <p class="mb-2">
                        Are you sure you want to delete these working hours?
                    </p>

                    <p
                        id="deleteAvailabilityDetails"
                        class="fw-semibold mb-2"
                    ></p>

                    <small class="text-muted">
                        This action cannot be undone.
                    </small>

                    <div
                        id="deleteAvailabilityError"
                        class="alert alert-danger mt-3 mb-0"
                        hidden
                    ></div>

                </div>

                <div class="modal-footer">

                    <button
                        type="button"
                        id="cancelDeleteAvailabilityButton"
                        class="btn btn-outline-secondary"
                        data-bs-dismiss="modal"
                    >
                        Cancel
                    </button>

                    <button
                        type="button"
                        id="confirmDeleteAvailabilityButton"
                        class="btn btn-danger"
                    >
                        Delete Working Hours
                    </button>

                </div>

            </div>
        </div>
    `;

    document.body.appendChild(deleteModalElement);

    deleteConfirmationModal = new bootstrap.Modal(
        deleteModalElement
    );

    document.getElementById(
        "confirmDeleteAvailabilityButton"
    ).addEventListener(
        "click",
        handleAvailabilityDelete
    );

    deleteModalElement.addEventListener(
        "hidden.bs.modal",
        resetDeleteModal
    );
}

function resetDeleteModal() {
    deletingRecordId = null;

    const error = document.getElementById(
        "deleteAvailabilityError"
    );

    const deleteButton = document.getElementById(
        "confirmDeleteAvailabilityButton"
    );

    const cancelButton = document.getElementById(
        "cancelDeleteAvailabilityButton"
    );

    setVisible(error, false);

    if (deleteButton) {
        deleteButton.disabled = false;
        deleteButton.textContent = "Delete Working Hours";
    }

    if (cancelButton) {
        cancelButton.disabled = false;
    }
}

function openDeleteConfirmation(record) {
    deletingRecordId = record.id;

    const details = document.getElementById(
        "deleteAvailabilityDetails"
    );

    details.textContent =
        `${DAY_NAMES[record.day_of_week]}: ` +
        `${formatTime(record.start_time)} - ` +
        `${formatTime(record.end_time)}`;

    deleteConfirmationModal.show();
}

function showDeleteError(message) {
    const error = document.getElementById(
        "deleteAvailabilityError"
    );

    if (error) {
        error.textContent = message;
        setVisible(error, true);
    }
}

function resetModal() {
    const form = document.getElementById("availabilityForm");
    const error = document.getElementById("availabilityFormError");
    const saveButton = document.getElementById("saveAvailabilityButton");

    form?.reset();

    setVisible(error, false);

    if (saveButton) {
        saveButton.disabled = false;
        saveButton.textContent = "Save Working Hours";
    }

    editingRecordId = null;
}

function showModalError(message) {
    const error = document.getElementById("availabilityFormError");

    if (error) {
        error.textContent = message;
        setVisible(error, true);
    }
}

function openCreateModal() {
    resetModal();

    document.getElementById("availabilityModalTitle").textContent =
        "Add Working Hours";

    document.getElementById("saveAvailabilityButton").textContent =
        "Save Working Hours";

    availabilityModal.show();
}

function openEditModal(record) {
    resetModal();

    editingRecordId = record.id;

    document.getElementById("availabilityModalTitle").textContent =
        "Edit Working Hours";

    document.getElementById("availabilityDay").value =
        String(record.day_of_week);

    document.getElementById("availabilityStartTime").value =
        String(record.start_time).slice(0, 5);

    document.getElementById("availabilityEndTime").value =
        String(record.end_time).slice(0, 5);

    document.getElementById("availabilityIsAvailable").checked =
        Boolean(record.is_available);

    document.getElementById("saveAvailabilityButton").textContent =
        "Update Working Hours";

    availabilityModal.show();
}


function createAvailabilityPeriod(record) {
    const period = document.createElement("div");
    period.className = "availability-period";

    const information = document.createElement("div");
    information.className = "availability-period-information";

    const time = document.createElement("span");
    time.className = "availability-period-time";
    time.textContent =
        `${formatTime(record.start_time)} - ${formatTime(record.end_time)}`;

    const status = document.createElement("span");
    status.className = record.is_available
        ? "availability-status available"
        : "availability-status unavailable";

    status.textContent = record.is_available
        ? "Available"
        : "Unavailable";

    information.append(time, status);

    const actions = document.createElement("div");
    actions.className = "availability-period-actions";

    const editButton = document.createElement("button");
    editButton.type = "button";
    editButton.className = "btn btn-sm btn-outline-primary";
    editButton.textContent = "Edit";
    editButton.dataset.availabilityId = String(record.id);

    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "btn btn-sm btn-outline-danger";
    deleteButton.textContent = "Delete";
    deleteButton.dataset.deleteAvailabilityId = String(record.id);

    actions.append(editButton, deleteButton);

    period.append(information, actions);

    return period;
}


function renderSchedule(records) {
    elements.schedule.innerHTML = "";

    const groupedRecords = DAY_NAMES.map((day, index) => ({
        day,
        records: records
            .filter(record => Number(record.day_of_week) === index)
            .sort((a, b) =>
                String(a.start_time).localeCompare(String(b.start_time))
            )
    }));

    groupedRecords.forEach(day => {
        const dayCard = document.createElement("div");
        dayCard.className = "availability-day";

        const heading = document.createElement("h5");
        heading.className = "availability-day-name";
        heading.textContent = day.day;

        const periods = document.createElement("div");
        periods.className = "availability-periods";

        if (day.records.length === 0) {
            const message = document.createElement("p");
            message.className = "availability-no-hours";
            message.textContent = "No working hours configured";

            periods.appendChild(message);
        } else {
            day.records.forEach(record => {
                periods.appendChild(createAvailabilityPeriod(record));
            });
        }

        dayCard.append(heading, periods);
        elements.schedule.appendChild(dayCard);
    });
}

function showError(message) {
    setVisible(elements.loading, false);
    setVisible(elements.empty, false);
    setVisible(elements.schedule, false);
    setVisible(elements.error, true);

    if (elements.errorMessage) {
        elements.errorMessage.textContent = message;
    }
}

async function loadAvailability() {
    setVisible(elements.loading, true);
    setVisible(elements.error, false);
    setVisible(elements.empty, false);
    setVisible(elements.schedule, false);

    try {
        const records = await apiClient.get(
            API_ENDPOINTS.AVAILABILITY.LIST_MANAGE
        );

        if (!Array.isArray(records)) {
            throw new Error(
                "The server returned an invalid availability response."
            );
        }

        availabilityRecords = records;

        setVisible(elements.loading, false);

        if (records.length === 0) {
            setVisible(elements.empty, true);
            return;
        }

        renderSchedule(records);
        setVisible(elements.schedule, true);

    } catch (error) {
        console.error("Unable to load barber availability:", error);

        showError(
            error.message || "Unable to load your weekly availability."
        );
    }
}

async function handleAvailabilitySubmit(event) {
    event.preventDefault();

    const dayOfWeek = Number(
        document.getElementById("availabilityDay").value
    );

    const startTime =
        document.getElementById("availabilityStartTime").value;

    const endTime =
        document.getElementById("availabilityEndTime").value;

    const isAvailable =
        document.getElementById("availabilityIsAvailable").checked;

    const saveButton = document.getElementById("saveAvailabilityButton");

    if (!startTime || !endTime) {
        showModalError("Please provide both working hours.");
        return;
    }

    if (startTime >= endTime) {
        showModalError("The end time must be later than the start time.");
        return;
    }

    const payload = {
        day_of_week: dayOfWeek,
        start_time: startTime,
        end_time: endTime,
        is_available: isAvailable
    };

    saveButton.disabled = true;
    saveButton.textContent = "Saving...";

    try {
        if (editingRecordId !== null) {
            await apiClient.patch(
                API_ENDPOINTS.AVAILABILITY.UPDATE(editingRecordId),
                payload
            );
        } else {
            await apiClient.post(
                API_ENDPOINTS.AVAILABILITY.CREATE,
                payload
            );
        }

        availabilityModal.hide();

        await loadAvailability();

    } catch (error) {
        console.error("Unable to save availability:", error);

        showModalError(
            error.message || "Unable to save your working hours."
        );

        saveButton.disabled = false;
        saveButton.textContent = editingRecordId !== null
            ? "Update Working Hours"
            : "Save Working Hours";
    }
}

export function initializeAvailability() {
    if (!elements.schedule) {
        console.warn("Availability section was not found.");
        return;
    }

    createAvailabilityModal();
    createDeleteConfirmationModal();

    elements.refreshButton?.addEventListener(
        "click",
        loadAvailability
    );

    elements.retryButton?.addEventListener(
        "click",
        loadAvailability
    );

    elements.addButton?.addEventListener(
        "click",
        openCreateModal
    );

    elements.schedule.addEventListener("click", event => {
    const deleteButton = event.target.closest(
        "[data-delete-availability-id]"
    );

    const editButton = event.target.closest(
        "[data-availability-id]"
    );

    const clickedButton = deleteButton || editButton;

    if (!clickedButton) {
        return;
    }

    const recordId = deleteButton
        ? deleteButton.dataset.deleteAvailabilityId
        : editButton.dataset.availabilityId;

    const record = availabilityRecords.find(
        item => String(item.id) === recordId
    );

    if (!record) {
        return;
    }

    if (deleteButton) {
        openDeleteConfirmation(record);
        return;
    }

    openEditModal(record);
});

    loadAvailability();
}

async function handleAvailabilityDelete() {
    if (deletingRecordId === null) {
        return;
    }

    const deleteButton = document.getElementById(
        "confirmDeleteAvailabilityButton"
    );

    const cancelButton = document.getElementById(
        "cancelDeleteAvailabilityButton"
    );

    const recordId = deletingRecordId;

    deleteButton.disabled = true;
    deleteButton.textContent = "Deleting...";

    cancelButton.disabled = true;

    try {
        await apiClient.delete(
            API_ENDPOINTS.AVAILABILITY.DELETE(recordId)
        );

        deleteConfirmationModal.hide();

        await loadAvailability();

    } catch (error) {
        console.error("Unable to delete availability:", error);

        showDeleteError(
            error.message || "Unable to delete these working hours."
        );

        deleteButton.disabled = false;
        deleteButton.textContent = "Delete Working Hours";

        cancelButton.disabled = false;
    }
}
