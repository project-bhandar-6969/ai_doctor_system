
// ======================================================
// MediBook - Complete Frontend JavaScript
// ======================================================


// ======================================================
// GLOBAL VARIABLES
// ======================================================

const SPECIALTY_ICONS = {
    "Cardiology": "❤️",
    "Neurology": "🧠",
    "Orthopedics": "🦴",
    "Dermatology": "🩹",
    "Gastroenterology": "🫁",
    "General Medicine": "🩺",
    "Psychiatry": "💬"
};

let allDoctors = [];
let currentFilter = "";
let allAppointmentsCache = [];
let chatRequestInProgress = false;


// ======================================================
// INITIALIZATION
// ======================================================

document.addEventListener("DOMContentLoaded", () => {

    console.log("MediBook JavaScript initialized.");

    loadSpecialties();
    loadDoctors();
    setMinDate();

    // Specialty filter
    document
        .getElementById("specialtyFilter")
        ?.addEventListener("change", function () {
            currentFilter = this.value;
            loadDoctors(currentFilter);
        });

    // Doctor search
    document
        .getElementById("doctorSearchInput")
        ?.addEventListener("keydown", function (event) {
            if (event.key === "Enter") {
                event.preventDefault();
                loadDoctors();
            }
        });

    // Doctor location search
    document
        .getElementById("doctorLocationInput")
        ?.addEventListener("keydown", function (event) {
            if (event.key === "Enter") {
                event.preventDefault();
                loadDoctors();
            }
        });

    // Booking modal overlay
    document
        .getElementById("bookingModal")
        ?.addEventListener("click", function (event) {
            if (event.target === this) {
                closeModal();
            }
        });

    // ==================================================
    // CONNECT CHAT SEND BUTTON
    // ==================================================

    const sendButton = document.querySelector(
        "#sendChatButton, .send-btn"
    );

    if (sendButton) {

        sendButton.type = "button";

        // Assigning onclick replaces any existing inline
        // onclick="sendChat()" handler, preventing double calls.
        sendButton.onclick = function (event) {
            event.preventDefault();
            sendChat();
        };

        console.log("Chat Send button connected.");

    } else {

        console.error("Chat Send button not found. Check its ID/class.");

    }

    // ==================================================
    // CHAT KEYBOARD SUPPORT
    // ==================================================

    const chatInput = document.getElementById("chatInput");

    if (chatInput) {

        chatInput.addEventListener("keydown", function (event) {

            if (event.key === "Enter" && !event.shiftKey) {

                event.preventDefault();
                sendChat();

            }

        });

    }

});


// ======================================================
// HTML ESCAPING
// ======================================================

function escapeHTML(value) {

    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);

}

function escHtml(value) {
    return escapeHTML(value);
}


// ======================================================
// DATE
// ======================================================

function setMinDate() {

    const dateInput = document.getElementById("pDate");

    if (!dateInput) return;

    const today = new Date();

    const localDate =
        `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;

    dateInput.min = localDate;

}


// ======================================================
// NAVIGATION
// ======================================================

function showSection(name, btn) {

    document.querySelectorAll(".section").forEach(section => {
        section.classList.remove("active");
    });

    document.querySelectorAll(".nav-btn").forEach(button => {
        button.classList.remove("active");
    });

    document
        .getElementById(`section-${name}`)
        ?.classList.add("active");

    if (btn) {
        btn.classList.add("active");
    }

    if (name === "all-appointments") {
        loadAllAppointments();
    }

}


// ======================================================
// LOAD SPECIALTIES
// ======================================================

async function loadSpecialties() {

    try {

        const response = await fetch("/api/specialties");

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Could not load specialties.");
        }

        const select = document.getElementById("specialtyFilter");

        if (!select) return;

        select.innerHTML = '<option value="">All Specialties</option>';

        (data.specialties || []).forEach(specialty => {

            const option = document.createElement("option");

            option.value = specialty;
            option.textContent = specialty;

            select.appendChild(option);

        });

        select.value = currentFilter;

    } catch (error) {

        console.error("Error loading specialties:", error);

    }

}


// ======================================================
// LOAD AND FILTER DOCTORS
// ======================================================

async function loadDoctors(specialty = undefined) {

    const grid = document.getElementById("doctorGrid");

    try {

        const select = document.getElementById("specialtyFilter");

        const selectedSpecialty =
            specialty !== undefined
                ? specialty
                : (select?.value || currentFilter || "");

        currentFilter = selectedSpecialty;

        const location =
            document.getElementById("doctorLocationInput")?.value.trim() || "";

        const query =
            document.getElementById("doctorSearchInput")?.value.trim() || "";

        const params = new URLSearchParams();

        if (selectedSpecialty) {
            params.set("specialty", selectedSpecialty);
        }

        if (location) {
            params.set("location", location);
        }

        if (query) {
            params.set("q", query);
        }

        if (grid) {
            grid.innerHTML =
                '<p class="loading-message">Loading doctors...</p>';
        }

        const response = await fetch(
            `/api/doctors?${params.toString()}`
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Could not load doctors.");
        }

        allDoctors = data.doctors || [];

        renderDoctorGrid(allDoctors);

        console.log("Doctors received:", allDoctors.length);

    } catch (error) {

        console.error("loadDoctors:", error);

        if (grid) {
            grid.innerHTML = `
                <div class="empty-state">
                    <p>Unable to load doctors. Please try again.</p>
                </div>
            `;
        }

    }

}


// ======================================================
// RENDER DOCTOR CARDS
// ======================================================

function renderDoctorGrid(doctors) {

    const grid = document.getElementById("doctorGrid");

    if (!grid) return;

    grid.innerHTML = "";

    if (!doctors || doctors.length === 0) {

        grid.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">🔍</div>
                <p>No doctors found. Try changing your search filters.</p>
            </div>
        `;

        return;

    }

    doctors.forEach(doc => {

        const icon = SPECIALTY_ICONS[doc.specialty] || "👨‍⚕️";

        const card = document.createElement("div");

        card.className = "doctor-card";

        card.innerHTML = `
            <div class="doctor-card-top">

                <div class="doctor-avatar">${icon}</div>

                <div class="doctor-info">

                    <h3>${escapeHTML(doc.name)}</h3>

                    <span class="specialty-tag">
                        ${escapeHTML(doc.specialty)}
                    </span>

                </div>

            </div>

            <p class="doctor-desc">
                ${escapeHTML(doc.description || "No description available.")}
            </p>

            <div class="doctor-meta">

                <span>
                    🏅 ${escapeHTML(doc.experience || "Not specified")}
                </span>

                <span>
                    📅 ${escapeHTML(doc.available || "Not specified")}
                </span>

            </div>

            ${renderDoctorMetadata(doc)}
        `;

        const bookingButton = document.createElement("button");

        bookingButton.className = "btn-book";
        bookingButton.textContent = "Book Appointment";

        bookingButton.addEventListener("click", () => {

            openBooking(doc.id, doc.name, doc.specialty);

        });

        card.appendChild(bookingButton);

        grid.appendChild(card);

    });

}


// ======================================================
// DOCTOR METADATA
// ======================================================

function renderDoctorMetadata(doctor) {

    const hasRating =
        doctor.rating !== null &&
        doctor.rating !== undefined &&
        doctor.rating !== "" &&
        Number.isFinite(Number(doctor.rating));

    const rating = hasRating
        ? `${Number(doctor.rating).toFixed(1)}/5`
        : (doctor.rating_label || "Not standardized");

    const rawSources = String(doctor.source_url || "")
        .split(/[;\n]+/)
        .map(url => url.trim())
        .filter(Boolean);

    const sources = rawSources.filter(url => {

        try {

            const parsed = new URL(url);

            return parsed.protocol === "https:";

        } catch {

            return false;

        }

    });

    const sourceHTML = sources.map((url, index) => `

        <a href="${escapeHTML(url)}"
           target="_blank"
           rel="noopener noreferrer">
           Source ${index + 1}
        </a>

    `).join(" | ");

    return `

        <div class="doctor-extra-details">

            <p>
                <strong>Qualification:</strong>
                ${escapeHTML(doctor.qualification || "Not specified")}
            </p>

            <p>
                <strong>Location:</strong>
                ${escapeHTML(doctor.location || "Not specified")}
            </p>

            <p>
                <strong>Public rating:</strong>
                ${escapeHTML(rating)}
            </p>

            <p>
                <strong>Public evidence:</strong>
                ${escapeHTML(doctor.pros_cons || doctor.description || "Not available")}
            </p>

            <p>
                <strong>References:</strong>
                ${sourceHTML || "No source link available"}
            </p>

        </div>

    `;

}


// ======================================================
// CHAT SHORTCUTS
// ======================================================

function fillChat(text) {

    const input = document.getElementById("chatInput");

    if (!input) return;

    input.value = text;

    input.focus();

    const chatButton = document.querySelector(".nav-btn:first-child");

    if (chatButton && !chatButton.classList.contains("active")) {
        chatButton.click();
    }

}


// ======================================================
// CHAT KEYBOARD COMPATIBILITY
// ======================================================

function handleChatKey(event) {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        sendChat();

    }

}


// ======================================================
// SEND SYMPTOMS TO AI
// ======================================================

async function sendChat() {

    if (chatRequestInProgress) return;

    const input = document.getElementById("chatInput");

    const locationInput = document.getElementById("chatLocation");

    const chatBox = document.getElementById("chatMessages");

    const sendButton = document.querySelector(
        "#sendChatButton, .send-btn"
    );

    if (!input || !chatBox) {

        console.error(
            "Chat input or chat message container is missing."
        );

        return;

    }

    const message = input.value.trim();

    const location = locationInput?.value.trim() || "";

    if (!message) {

        showToast("Please describe your symptoms first.", "error");

        input.focus();

        return;

    }

    chatRequestInProgress = true;

    appendMessage("user", message);

    input.value = "";

    if (sendButton) {

        sendButton.disabled = true;

        sendButton.textContent = "Sending...";

    }

    const typingId = appendTyping();

    try {

        const response = await fetch("/api/chat", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                message: message,

                location: location

            })

        });

        const data = await response.json();

        removeTyping(typingId);

        if (!response.ok || !data.success) {

            throw new Error(
                data.error || "Unable to process your symptoms."
            );

        }

        appendBotMessage(
            data.message || "Your request was processed.",
            data.doctors || []
        );

    } catch (error) {

        console.error("Chat error:", error);

        removeTyping(typingId);

        appendMessage(
            "bot",
            error.message || "Connection error. Please try again."
        );

    } finally {

        chatRequestInProgress = false;

        if (sendButton) {

            sendButton.disabled = false;

            sendButton.textContent = "Send ➤";

        }

    }

}


// ======================================================
// APPEND USER/BOT MESSAGE
// ======================================================

function appendMessage(role, text) {

    const box = document.getElementById("chatMessages");

    if (!box) return;

    const div = document.createElement("div");

    div.className =
        `msg ${role === "user" ? "user-msg" : "bot-msg"}`;

    const avatar = document.createElement("div");

    avatar.className = "msg-avatar";

    avatar.textContent = role === "user" ? "👤" : "🤖";

    const bubble = document.createElement("div");

    bubble.className = "msg-bubble";

    bubble.textContent = text;

    div.appendChild(avatar);

    div.appendChild(bubble);

    box.appendChild(div);

    box.scrollTop = box.scrollHeight;

}


// ======================================================
// APPEND AI RESPONSE AND DOCTOR RECOMMENDATIONS
// ======================================================

function appendBotMessage(text, doctors) {

    const box = document.getElementById("chatMessages");

    if (!box) return;

    const div = document.createElement("div");

    div.className = "msg bot-msg";

    const avatar = document.createElement("div");

    avatar.className = "msg-avatar";

    avatar.textContent = "🤖";

    const bubble = document.createElement("div");

    bubble.className = "msg-bubble";

    const messageParagraph = document.createElement("p");

    messageParagraph.textContent = text || "";

    bubble.appendChild(messageParagraph);

    if (doctors && doctors.length > 0) {

        const doctorGrid = document.createElement("div");

        doctorGrid.className = "chat-doctor-grid";

        doctors.forEach(doc => {

            const icon =
                SPECIALTY_ICONS[doc.specialty] || "👨‍⚕️";

            const doctorCard = document.createElement("div");

            doctorCard.className = "chat-doctor-card";

            doctorCard.innerHTML = `

                <h4>
                    ${icon} ${escapeHTML(doc.name)}
                </h4>

                <p>
                    ${escapeHTML(doc.specialty)}
                </p>

                <p>
                    ${escapeHTML(doc.experience || "Experience not specified")}
                </p>

                <p style="margin-bottom:8px;color:#475569;">
                    ${escapeHTML(doc.location || doc.available || "Availability not specified")}
                </p>

            `;

            const button = document.createElement("button");

            button.className = "btn-book-sm";

            button.textContent = "📅 Book Now";

            button.addEventListener("click", () => {

                openBooking(doc.id, doc.name, doc.specialty);

            });

            doctorCard.appendChild(button);

            doctorGrid.appendChild(doctorCard);

        });

        bubble.appendChild(doctorGrid);

    }

    div.appendChild(avatar);

    div.appendChild(bubble);

    box.appendChild(div);

    box.scrollTop = box.scrollHeight;

}


// ======================================================
// TYPING INDICATOR
// ======================================================

function appendTyping() {

    const box = document.getElementById("chatMessages");

    if (!box) return null;

    const div = document.createElement("div");

    const id = "typing-" + Date.now();

    div.id = id;

    div.className = "msg bot-msg";

    div.innerHTML = `

        <div class="msg-avatar">🤖</div>

        <div class="msg-bubble">

            <div class="typing-dots">

                <span></span>
                <span></span>
                <span></span>

            </div>

        </div>

    `;

    box.appendChild(div);

    box.scrollTop = box.scrollHeight;

    return id;

}


function removeTyping(id) {

    if (!id) return;

    const element = document.getElementById(id);

    if (element) {
        element.remove();
    }

}


// ======================================================
// OPEN BOOKING MODAL
// ======================================================

function openBooking(doctorId, doctorName, specialty) {

    const modal = document.getElementById("bookingModal");

    if (!modal) return;

    const icon = SPECIALTY_ICONS[specialty] || "👨‍⚕️";

    const doctorIdInput = document.getElementById("selectedDoctorId");

    if (doctorIdInput) {
        doctorIdInput.value = doctorId;
    }

    const doctorInfo = document.getElementById("modalDoctorInfo");

    if (doctorInfo) {

        doctorInfo.innerHTML =
            `${icon} <strong>${escapeHTML(doctorName)}</strong> — ${escapeHTML(specialty)}`;

    }

    [
        "pName",
        "pEmail",
        "pPhone",
        "pReason"
    ].forEach(id => {

        const element = document.getElementById(id);

        if (element) {
            element.value = "";
        }

    });

    const dateInput = document.getElementById("pDate");

    const timeInput = document.getElementById("pTime");

    if (dateInput) dateInput.value = "";

    if (timeInput) timeInput.value = "";

    setMinDate();

    modal.classList.add("open");

}


// ======================================================
// CLOSE BOOKING MODAL
// ======================================================

function closeModal() {

    document
        .getElementById("bookingModal")
        ?.classList.remove("open");

}


// ======================================================
// SUBMIT APPOINTMENT
// ======================================================

async function submitBooking() {

    const getValue = id =>
        document.getElementById(id)?.value.trim() || "";

    const payload = {

        patient_name: getValue("pName"),

        patient_email: getValue("pEmail"),

        patient_phone: getValue("pPhone"),

        doctor_id: getValue("selectedDoctorId"),

        appt_date: getValue("pDate"),

        appt_time: getValue("pTime"),

        reason: getValue("pReason")

    };

    if (
        !payload.patient_name ||
        !payload.patient_email ||
        !payload.doctor_id ||
        !payload.appt_date ||
        !payload.appt_time
    ) {

        showToast("Please fill in all required fields.", "error");

        return;

    }

    try {

        const response = await fetch("/api/book", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(payload)

        });

        const data = await response.json();

        if (response.ok && data.success) {

            closeModal();

            showToast(`✅ ${data.message}`, "success");

        } else {

            showToast(data.error || "Booking failed.", "error");

        }

    } catch (error) {

        console.error("Booking error:", error);

        showToast("Connection error. Please try again.", "error");

    }

}


// ======================================================
// LOOKUP MY APPOINTMENTS
// ======================================================

async function lookupAppointments() {

    const email =
        document.getElementById("lookupEmail")?.value.trim() || "";

    if (!email) {

        showToast("Please enter your email.", "error");

        return;

    }

    const listElement =
        document.getElementById("appointmentsList");

    if (!listElement) return;

    listElement.innerHTML =
        '<p style="color:#64748b;font-size:13px;">Loading...</p>';

    try {

        const response = await fetch(
            `/api/my-appointments?email=${encodeURIComponent(email)}`
        );

        const data = await response.json();

        if (!response.ok || !data.success) {

            listElement.innerHTML =
                '<p class="empty-state">Error fetching appointments.</p>';

            return;

        }

        if (!data.appointments || data.appointments.length === 0) {

            listElement.innerHTML = `

                <div class="empty-state">

                    <div class="empty-icon">📋</div>

                    <p>No appointments found for this email.</p>

                </div>

            `;

            return;

        }

        listElement.innerHTML = "";

        data.appointments.forEach(appt => {

            const icon =
                SPECIALTY_ICONS[appt.specialty] || "🩺";

            const card = document.createElement("div");

            card.className = "appt-card";

            card.innerHTML = `

                <div class="appt-icon">${icon}</div>

                <div class="appt-info">

                    <h4>${escapeHTML(appt.doctor_name)}</h4>

                    <p>
                        ${escapeHTML(appt.specialty)}
                        &nbsp;·&nbsp;
                        ${escapeHTML(appt.appt_date)}
                        at
                        ${escapeHTML(appt.appt_time)}
                    </p>

                    ${appt.reason ? `

                        <p style="margin-top:2px;font-style:italic;">
                            "${escapeHTML(appt.reason)}"
                        </p>

                    ` : ""}

                </div>

                <span class="appt-status">
                    ${escapeHTML(appt.status)}
                </span>

            `;

            listElement.appendChild(card);

        });

    } catch (error) {

        console.error("Appointment lookup error:", error);

        listElement.innerHTML =
            '<p style="color:#dc2626;font-size:13px;">Connection error.</p>';

    }

}


// ======================================================
// LOAD ALL APPOINTMENTS
// ======================================================

async function loadAllAppointments() {

    const tableElement =
        document.getElementById("allAppointmentsTable");

    const statsElement =
        document.getElementById("apptStats");

    if (!tableElement || !statsElement) return;

    tableElement.innerHTML =
        '<p style="color:#64748b;font-size:13px;padding:12px 0;">Loading...</p>';

    statsElement.innerHTML = "";

    try {

        const response = await fetch("/api/all-appointments");

        const data = await response.json();

        if (!response.ok || !data.success) {

            tableElement.innerHTML =
                '<p style="color:#dc2626;">Failed to load appointments.</p>';

            return;

        }

        allAppointmentsCache = data.appointments || [];

        renderAllAppointments(allAppointmentsCache);

    } catch (error) {

        console.error("All appointments error:", error);

        tableElement.innerHTML =
            '<p style="color:#dc2626;font-size:13px;">Connection error.</p>';

    }

}


// ======================================================
// FILTER ALL APPOINTMENTS
// ======================================================

function filterAllAppointments() {

    const query =
        document.getElementById("allApptSearch")?.value.toLowerCase() || "";

    const filtered = allAppointmentsCache.filter(appt => {

        return (

            String(appt.patient_name || "").toLowerCase().includes(query) ||

            String(appt.patient_email || "").toLowerCase().includes(query) ||

            String(appt.doctor_name || "").toLowerCase().includes(query) ||

            String(appt.specialty || "").toLowerCase().includes(query) ||

            String(appt.reason || "").toLowerCase().includes(query)

        );

    });

    renderAllAppointments(filtered);

}


// ======================================================
// RENDER ALL APPOINTMENTS
// ======================================================

function renderAllAppointments(list) {

    const tableElement =
        document.getElementById("allAppointmentsTable");

    const statsElement =
        document.getElementById("apptStats");

    if (!tableElement || !statsElement) return;

    const total = list.length;

    const specialtyMap = {};

    list.forEach(appt => {

        specialtyMap[appt.specialty] =
            (specialtyMap[appt.specialty] || 0) + 1;

    });

    const topSpecialty =
        Object.entries(specialtyMap)
            .sort((a, b) => b[1] - a[1])[0];

    statsElement.innerHTML = `

        <div class="stat-pill">
            📋 Total: <strong>${total}</strong>
        </div>

        ${topSpecialty ? `

            <div class="stat-pill">

                🏆 Most booked:

                <strong>
                    ${escapeHTML(topSpecialty[0])}
                    (${topSpecialty[1]})
                </strong>

            </div>

        ` : ""}

        ${Object.keys(specialtyMap).map(specialty => `

            <div class="stat-pill">

                ${SPECIALTY_ICONS[specialty] || "🩺"}

                ${escapeHTML(specialty)}:

                <strong>${specialtyMap[specialty]}</strong>

            </div>

        `).join("")}

    `;

    if (list.length === 0) {

        tableElement.innerHTML = `

            <div class="empty-state">

                <div class="empty-icon">📋</div>

                <p>No appointments found.</p>

            </div>

        `;

        return;

    }

    const rows = list.map((appt, index) => `

        <tr class="${index % 2 === 0 ? "row-even" : "row-odd"}">

            <td class="td-id">
                #${escapeHTML(appt.id)}
            </td>

            <td>

                <div class="td-name">
                    ${escapeHTML(appt.patient_name)}
                </div>

                <div class="td-sub">
                    ${escapeHTML(appt.patient_email)}
                </div>

            </td>

            <td>

                <div class="td-name">
                    ${escapeHTML(appt.doctor_name)}
                </div>

                <div class="td-sub">

                    ${SPECIALTY_ICONS[appt.specialty] || "🩺"}

                    ${escapeHTML(appt.specialty)}

                </div>

            </td>

            <td>

                <div class="td-name">
                    ${escapeHTML(appt.appt_date)}
                </div>

                <div class="td-sub">
                    ${escapeHTML(appt.appt_time)}
                </div>

            </td>

            <td class="td-reason">
                ${escapeHTML(appt.reason || "—")}
            </td>

            <td>

                <span class="appt-status">
                    ${escapeHTML(appt.status)}
                </span>

            </td>

        </tr>

    `).join("");

    tableElement.innerHTML = `

        <div class="table-wrap">

            <table class="appt-table">

                <thead>

                    <tr>
                        <th>ID</th>
                        <th>Patient</th>
                        <th>Doctor</th>
                        <th>Date & Time</th>
                        <th>Reason</th>
                        <th>Status</th>
                    </tr>

                </thead>

                <tbody>
                    ${rows}
                </tbody>

            </table>

        </div>

    `;

}


// ======================================================
// TOAST NOTIFICATIONS
// ======================================================

function showToast(message, type = "") {

    const toast = document.getElementById("toast");

    if (!toast) return;

    toast.textContent = message;

    toast.className = `toast ${type} show`;

    setTimeout(() => {

        toast.classList.remove("show");

    }, 3500);

}
