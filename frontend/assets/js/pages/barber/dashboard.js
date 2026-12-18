
/**
 * FadesOnWheelz
 * Barber Dashboard Controller
 *
 * Handles barber authentication, dashboard initialization,
 * user details, navigation and logout.
 */

import {
    validateSession,
    logout,
    redirectByRole
} from "../../services/auth-service.js";

import { initializeAppointments } from "./appointments.js";
import { initializeAvailability } from "./availability.js";


/* =========================================
   DOM ELEMENTS
========================================= */

const dashboardLoading = document.getElementById("dashboardLoading");
const barberDashboard = document.getElementById("barberDashboard");

const barberName = document.getElementById("barberName");
const welcomeName = document.getElementById("welcomeName");
const userAvatar = document.getElementById("userAvatar");

const logoutButton = document.getElementById("logoutButton");

const barberSidebar = document.getElementById("barberSidebar");
const sidebarToggle = document.getElementById("sidebarToggle");
const sidebarBackdrop = document.getElementById("sidebarBackdrop");


/* =========================================
   USER DETAILS
========================================= */

function displayUserDetails(user) {

    const fullName = user.full_name?.trim() || "Barber";

    // Display the barber's full name.
    barberName.textContent = fullName;

    // Display the barber's first name in the welcome heading.
    const firstName = fullName.split(/\s+/)[0];

    welcomeName.textContent = firstName;

    // Generate initials for the avatar.
    const initials = fullName
        .split(/\s+/)
        .filter(Boolean)
        .slice(0, 2)
        .map(part => part.charAt(0))
        .join("")
        .toUpperCase();

    userAvatar.textContent = initials || "B";
}


/* =========================================
   MOBILE SIDEBAR
========================================= */

function openSidebar() {

    barberSidebar.classList.add("show");
    sidebarBackdrop.classList.add("show");

    sidebarToggle.setAttribute("aria-expanded", "true");
    sidebarToggle.setAttribute(
        "aria-label",
        "Close navigation menu"
    );

}


function closeSidebar() {

    barberSidebar.classList.remove("show");
    sidebarBackdrop.classList.remove("show");

    sidebarToggle.setAttribute("aria-expanded", "false");
    sidebarToggle.setAttribute(
        "aria-label",
        "Open navigation menu"
    );

}


function initializeSidebar() {

    sidebarToggle.addEventListener("click", () => {

        const isOpen = barberSidebar.classList.contains("show");

        if (isOpen) {
            closeSidebar();
        } else {
            openSidebar();
        }

    });

    // Close the sidebar when the backdrop is clicked.
    sidebarBackdrop.addEventListener("click", closeSidebar);

    // Close the sidebar after selecting a navigation link.
    barberSidebar.querySelectorAll(".sidebar-link[href]").forEach(link => {

        link.addEventListener("click", closeSidebar);

    });

    // Close the sidebar when Escape is pressed.
    document.addEventListener("keydown", event => {

        if (event.key === "Escape") {
            closeSidebar();
        }

    });

}


/* =========================================
   LOGOUT
========================================= */

function initializeLogout() {

    logoutButton.addEventListener("click", () => {

        logout();

        window.location.href = "/pages/auth/login.html";

    });

}


/* =========================================
   DASHBOARD INITIALIZATION
========================================= */

async function initializeDashboard() {

    try {

        // Verify the user's authentication session.
        const user = await validateSession();

        // Redirect unauthenticated users to login.
        if (!user) {

            window.location.href = "/pages/auth/login.html";

            return;

        }

        // Prevent customers from accessing the barber dashboard.
        if (user.role !== "barber") {

            redirectByRole(user);

            return;

        }

        // Display the authenticated barber's details.
        displayUserDetails(user);

        // Initialize dashboard interactions.
        initializeSidebar();
        initializeLogout();

        // Hide the authentication loading screen.
        dashboardLoading.hidden = true;

        // Reveal the barber dashboard.
        barberDashboard.hidden = false;

	    // Initialize appointment management.
        initializeAppointments();

        // Initialize barber availability management.
        initializeAvailability();

        console.log("FadesOnWheelz barber dashboard initialized.");

    } catch (error) {

        console.error(
            "Barber dashboard initialization failed:",
            error
        );

        dashboardLoading.innerHTML = `
            <div class="text-center">
                <p>Unable to load your dashboard.</p>
                <p>Please refresh the page or sign in again.</p>

                <a
                    href="/pages/auth/login.html"
                    class="btn btn-primary"
                >
                    Return to Login
                </a>
            </div>
        `;

    }

}


/* =========================================
   START APPLICATION
========================================= */

initializeDashboard();
