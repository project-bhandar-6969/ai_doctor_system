
const SPECIALTY_ICONS = {
  "Cardiology":       "❤️",
  "Neurology":        "🧠",
  "Orthopedics":      "🦴",
  "Dermatology":      "🩹",
  "Gastroenterology": "🫁",
  "General Medicine": "🩺",
  "Psychiatry":       "💬",
};

let allDoctors    = [];
let currentFilter = "";

document.addEventListener("DOMContentLoaded", () => {
  loadDoctors();
  setMinDate();
});

function setMinDate() {
  const today = new Date().toISOString().split("T")[0];
  const dateInput = document.getElementById("pDate");
  if (dateInput) dateInput.min = today;
}

function showSection(name, btn) {
  document.querySelectorAll(".section").forEach(s => s.classList.remove("active"));
  document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
  document.getElementById(`section-${name}`).classList.add("active");
  if (btn) btn.classList.add("active");
  if (name === "all-appointments") loadAllAppointments();
}

async function loadDoctors(specialty = "") {
  try {
    const url  = specialty ? `/api/doctors?specialty=${encodeURIComponent(specialty)}` : "/api/doctors";
    const res  = await fetch(url);
    const data = await res.json();
    if (!data.success) return;

    allDoctors = data.doctors;
    renderDoctorGrid(data.doctors);
  } catch (e) { console.error("loadDoctors:", e); }
}

function renderDoctorGrid(doctors) {
  const grid = document.getElementById("doctorGrid");
  grid.innerHTML = "";

  if (doctors.length === 0) {
    grid.innerHTML = `<div class="empty-state"><div class="empty-icon">🔍</div><p>No doctors found for this specialty.</p></div>`;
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
          <h3>${doc.name}</h3>
          <span class="specialty-tag">${doc.specialty}</span>
        </div>
      </div>
      <p class="doctor-desc">${doc.description}</p>
      <div class="doctor-meta">
        <span>🏅 ${doc.experience}</span>
        <span>📅 ${doc.available}</span>
      </div>
      <button class="btn-book" onclick="openBooking(${doc.id}, '${escHtml(doc.name)}', '${escHtml(doc.specialty)}')">
        Book Appointment
      </button>`;
    grid.appendChild(card);
  });
}

function fillChat(text) {
  const inp = document.getElementById("chatInput");
  inp.value = text;
  inp.focus();
  // Auto-switch to chat section
  const chatBtn = document.querySelector(".nav-btn:first-child");
  if (chatBtn && !chatBtn.classList.contains("active")) {
    chatBtn.click();
  }
}

function handleChatKey(e) {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendChat();
  }
}

async function sendChat() {
  const inp     = document.getElementById("chatInput");
  const message = inp.value.trim();
  if (!message) return;

  appendMessage("user", message);
  inp.value = "";

  // Typing indicator
  const typingId = appendTyping();

  try {
    const res  = await fetch("/api/chat", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ message })
    });
    const data = await res.json();
    removeTyping(typingId);

    if (data.success) {
      appendBotMessage(data.message, data.doctors);
    } else {
      appendMessage("bot", "Sorry, I couldn't process your request. Please try again.");
    }
  } catch (e) {
    removeTyping(typingId);
    appendMessage("bot", "Connection error. Please make sure the server is running.");
  }
}

function appendMessage(role, text) {
  const box  = document.getElementById("chatMessages");
  const div  = document.createElement("div");
  div.className = `msg ${role === "user" ? "user-msg" : "bot-msg"}`;
  div.innerHTML = `
    <div class="msg-avatar">${role === "user" ? "👤" : "🤖"}</div>
    <div class="msg-bubble">${text}</div>`;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function appendBotMessage(text, doctors) {
  const box = document.getElementById("chatMessages");
  const div = document.createElement("div");
  div.className = "msg bot-msg";

  let doctorHtml = "";
  if (doctors && doctors.length > 0) {
    doctorHtml = `<div class="chat-doctor-grid">`;
    doctors.forEach(doc => {
      const icon = SPECIALTY_ICONS[doc.specialty] || "👨‍⚕️";
      doctorHtml += `
        <div class="chat-doctor-card">
          <h4>${icon} ${doc.name}</h4>
          <p>${doc.experience} experience</p>
          <p style="margin-bottom:8px;color:#475569;">${doc.available}</p>
          <button class="btn-book-sm" onclick="openBooking(${doc.id}, '${escHtml(doc.name)}', '${escHtml(doc.specialty)}')">
            📅 Book Now
          </button>
        </div>`;
    });
    doctorHtml += `</div>`;
  }

  div.innerHTML = `
    <div class="msg-avatar">🤖</div>
    <div class="msg-bubble">
      <p>${text}</p>
      ${doctorHtml}
    </div>`;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function appendTyping() {
  const box = document.getElementById("chatMessages");
  const div = document.createElement("div");
  const id  = "typing-" + Date.now();
  div.id    = id;
  div.className = "msg bot-msg";
  div.innerHTML = `
    <div class="msg-avatar">🤖</div>
    <div class="msg-bubble">
      <div class="typing-dots">
        <span></span><span></span><span></span>
      </div>
    </div>`;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
  return id;
}

function removeTyping(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

function openBooking(doctorId, doctorName, specialty) {
  const icon = SPECIALTY_ICONS[specialty] || "👨‍⚕️";
  document.getElementById("selectedDoctorId").value = doctorId;
  document.getElementById("modalDoctorInfo").innerHTML =
    `${icon} <strong>${doctorName}</strong> — ${specialty}`;

  ["pName","pEmail","pPhone","pReason"].forEach(id => {
    document.getElementById(id).value = "";
  });
  document.getElementById("pDate").value = "";
  document.getElementById("pTime").value = "";

  document.getElementById("bookingModal").classList.add("open");
}

function closeModal() {
  document.getElementById("bookingModal").classList.remove("open");
}

document.getElementById("bookingModal").addEventListener("click", function(e) {
  if (e.target === this) closeModal();
});

async function submitBooking() {
  const payload = {
    patient_name:  document.getElementById("pName").value.trim(),
    patient_email: document.getElementById("pEmail").value.trim(),
    patient_phone: document.getElementById("pPhone").value.trim(),
    doctor_id:     document.getElementById("selectedDoctorId").value,
    appt_date:     document.getElementById("pDate").value,
    appt_time:     document.getElementById("pTime").value,
    reason:        document.getElementById("pReason").value.trim()
  };

  if (!payload.patient_name || !payload.patient_email || !payload.appt_date || !payload.appt_time) {
    showToast("Please fill in all required fields.", "error");
    return;
  }

  try {
    const res  = await fetch("/api/book", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify(payload)
    });
    const data = await res.json();

    if (data.success) {
      closeModal();
      showToast(`✅ ${data.message}`, "success");
    } else {
      showToast(data.error || "Booking failed.", "error");
    }
  } catch (e) {
    showToast("Connection error. Please try again.", "error");
  }
}

async function lookupAppointments() {
  const email = document.getElementById("lookupEmail").value.trim();
  if (!email) { showToast("Please enter your email.", "error"); return; }

  const listEl = document.getElementById("appointmentsList");
  listEl.innerHTML = `<p style="color:#64748b;font-size:13px;">Loading...</p>`;

  try {
    const res  = await fetch(`/api/my-appointments?email=${encodeURIComponent(email)}`);
    const data = await res.json();

    if (!data.success) { listEl.innerHTML = `<p class="empty-state">Error fetching appointments.</p>`; return; }

    if (data.appointments.length === 0) {
      listEl.innerHTML = `<div class="empty-state"><div class="empty-icon">📋</div><p>No appointments found for this email.</p></div>`;
      return;
    }

    listEl.innerHTML = "";
    data.appointments.forEach(appt => {
      const icon = SPECIALTY_ICONS[appt.specialty] || "🩺";
      const card = document.createElement("div");
      card.className = "appt-card";
      card.innerHTML = `
        <div class="appt-icon">${icon}</div>
        <div class="appt-info">
          <h4>${appt.doctor_name}</h4>
          <p>${appt.specialty} &nbsp;·&nbsp; ${appt.appt_date} at ${appt.appt_time}</p>
          ${appt.reason ? `<p style="margin-top:2px;font-style:italic;">"${appt.reason}"</p>` : ""}
        </div>
        <span class="appt-status">${appt.status}</span>`;
      listEl.appendChild(card);
    });
  } catch (e) {
    listEl.innerHTML = `<p style="color:#dc2626;font-size:13px;">Connection error.</p>`;
  }
}
let allAppointmentsCache = [];

async function loadAllAppointments() {
  const tableEl = document.getElementById("allAppointmentsTable");
  const statsEl = document.getElementById("apptStats");
  tableEl.innerHTML = `<p style="color:#64748b;font-size:13px;padding:12px 0;">Loading...</p>`;
  statsEl.innerHTML = "";

  try {
    const res  = await fetch("/api/all-appointments");
    const data = await res.json();
    if (!data.success) { tableEl.innerHTML = `<p style="color:#dc2626;">Failed to load appointments.</p>`; return; }

    allAppointmentsCache = data.appointments;
    renderAllAppointments(allAppointmentsCache);
  } catch (e) {
    tableEl.innerHTML = `<p style="color:#dc2626;font-size:13px;">Connection error.</p>`;
  }
}

function filterAllAppointments() {
  const q = document.getElementById("allApptSearch").value.toLowerCase();
  const filtered = allAppointmentsCache.filter(a =>
    a.patient_name.toLowerCase().includes(q)  ||
    a.patient_email.toLowerCase().includes(q) ||
    a.doctor_name.toLowerCase().includes(q)   ||
    a.specialty.toLowerCase().includes(q)     ||
    (a.reason || "").toLowerCase().includes(q)
  );
  renderAllAppointments(filtered);
}

function renderAllAppointments(list) {
  const tableEl = document.getElementById("allAppointmentsTable");
  const statsEl = document.getElementById("apptStats");
  const total    = list.length;
  const specMap  = {};
  list.forEach(a => { specMap[a.specialty] = (specMap[a.specialty] || 0) + 1; });
  const topSpec  = Object.entries(specMap).sort((a,b) => b[1]-a[1])[0];

  statsEl.innerHTML = `
    <div class="stat-pill">📋 Total: <strong>${total}</strong></div>
    ${topSpec ? `<div class="stat-pill">🏆 Most booked: <strong>${topSpec[0]} (${topSpec[1]})</strong></div>` : ""}
    ${Object.keys(specMap).map(s =>
      `<div class="stat-pill">${SPECIALTY_ICONS[s] || "🩺"} ${s}: <strong>${specMap[s]}</strong></div>`
    ).join("")}
  `;

  if (list.length === 0) {
    tableEl.innerHTML = `<div class="empty-state"><div class="empty-icon">📋</div><p>No appointments found.</p></div>`;
    return;
  }

  const rows = list.map((a, i) => `
    <tr class="${i % 2 === 0 ? "row-even" : "row-odd"}">
      <td class="td-id">#${a.id}</td>
      <td>
        <div class="td-name">${a.patient_name}</div>
        <div class="td-sub">${a.patient_email}</div>
      </td>
      <td>
        <div class="td-name">${a.doctor_name}</div>
        <div class="td-sub">${SPECIALTY_ICONS[a.specialty] || "🩺"} ${a.specialty}</div>
      </td>
      <td>
        <div class="td-name">${a.appt_date}</div>
        <div class="td-sub">${a.appt_time}</div>
      </td>
      <td class="td-reason">${a.reason || "<span style='color:#cbd5e1'>—</span>"}</td>
      <td><span class="appt-status">${a.status}</span></td>
    </tr>
  `).join("");

  tableEl.innerHTML = `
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
        <tbody>${rows}</tbody>
      </table>
    </div>
  `;
}

function showToast(msg, type = "") {
  const toast = document.getElementById("toast");
  toast.textContent = msg;
  toast.className   = `toast ${type} show`;
  setTimeout(() => toast.classList.remove("show"), 3500);
}

function escHtml(str) {
  return str.replace(/'/g, "\\'").replace(/"/g, "&quot;");
}