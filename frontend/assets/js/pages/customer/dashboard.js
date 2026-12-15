/**
 * FadesOnWheelz
 * Customer Dashboard Controller
 */

import {
    validateSession,
    logout,
    redirectByRole
} from "../../services/auth-service.js";


/* =========================================
   DOM ELEMENTS
========================================= */

const dashboardLoading = document.getElementById("dashboardLoading");
const customerDashboard = document.getElementById("customerDashboard");

const topbarUserName = document.getElementById("topbarUserName");
const welcomeUserName = document.getElementById("welcomeUserName");
const userAvatar = document.getElementById("userAvatar");

const logoutButton = document.getElementById("logoutButton");

const customerSidebar = document.getElementById("customerSidebar");
const sidebarToggle = document.getElementById("sidebarToggle");
const sidebarBackdrop = document.getElementById("sidebarBackdrop");


/* =========================================
   USER PROFILE
========================================= */

function displayUserDetails(user) {
    const fullName = user.full_name?.trim() || "Customer";

    // Display the user's full name in the top navigation.
    topbarUserName.textContent = fullName;

    // Display the user's first name in the welcome heading.
    const firstName = fullName.split(/\s+/)[0];

    welcomeUserName.textContent = firstName;

    // Generate initials for the avatar.
    const initials = fullName
        .split(/\s+/)
        .filter(Boolean)
        .slice(0, 2)
        .map(part => part.charAt(0))
        .join("")
        .toUpperCase();

    userAvatar.textContent = initials || "C";
}


/* =========================================
   MOBILE SIDEBAR
========================================= */

function openSidebar() {
    customerSidebar.classList.add("show");
    sidebarBackdrop.classList.add("show");

    sidebarToggle.setAttribute("aria-expanded", "true");
    sidebarToggle.setAttribute("aria-label", "Close navigation menu");
}


function closeSidebar() {
    customerSidebar.classList.remove("show");
    sidebarBackdrop.classList.remove("show");

    sidebarToggle.setAttribute("aria-expanded", "false");
    sidebarToggle.setAttribute("aria-label", "Open navigation menu");
}


function initializeSidebar() {
    sidebarToggle.addEventListener("click", () => {
        const isOpen = customerSidebar.classList.contains("show");

        if (isOpen) {
            closeSidebar();
        } else {
            openSidebar();
        }
    });

    // Close the sidebar when the backdrop is clicked.
    sidebarBackdrop.addEventListener("click", closeSidebar);

    // Close the sidebar after selecting a navigation link.
    customerSidebar.querySelectorAll(".sidebar-link[href]").forEach(link => {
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

        // Prevent users with other roles from accessing
        // the customer dashboard.
        if (user.role !== "customer") {
            redirectByRole(user);
            return;
        }

        // Populate the dashboard with customer details.
        displayUserDetails(user);

        // Initialize dashboard interactions.
        initializeSidebar();
        initializeLogout();

        // Hide the loading screen.
        dashboardLoading.hidden = true;

        // Display the customer dashboard.
        customerDashboard.hidden = false;

    } catch (error) {
        console.error("Customer dashboard initialization failed:", error);

        dashboardLoading.innerHTML = `
            <p>Unable to load your dashboard.</p>
            <p>Please refresh the page or sign in again.</p>
            <a href="/pages/auth/login.html" class="btn btn-primary">
                Return to Login
            </a>
        `;
    }
}


/* =========================================
   START APPLICATION
========================================= */

initializeDashboard();
