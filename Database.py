
import sqlite3
from datetime import datetime

DB_PATH = "clinic.db"


# ──────────────────────────────────────────────
# CONNECTION HELPER
# ──────────────────────────────────────────────
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # rows act like dicts
    return conn


# ──────────────────────────────────────────────
# INITIALIZE DATABASE
# ──────────────────────────────────────────────
def init_db():
    conn = get_connection()
    cur  = conn.cursor()

    # Doctors table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            specialty   TEXT NOT NULL,
            description TEXT,
            experience  TEXT,
            available   TEXT
        )
    """)

    # Appointments table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name   TEXT NOT NULL,
            patient_email  TEXT NOT NULL,
            patient_phone  TEXT,
            doctor_id      INTEGER NOT NULL,
            appt_date      TEXT NOT NULL,
            appt_time      TEXT NOT NULL,
            reason         TEXT,
            status         TEXT DEFAULT 'Pending',
            created_at     TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        )
    """)

    conn.commit()
    _seed_doctors(cur, conn)
    conn.close()


# ──────────────────────────────────────────────
# SEED DOCTORS (only if table is empty)
# ──────────────────────────────────────────────
def _seed_doctors(cur, conn):
    cur.execute("SELECT COUNT(*) FROM doctors")
    if cur.fetchone()[0] > 0:
        return   # already seeded

    doctors = [
        # ── Cardiology ──
        ("Dr. Aryan Mehta",    "Cardiology",       "Specialist in heart diseases, hypertension, and cardiac rehabilitation.",   "15 years", "Mon Wed Fri"),
        ("Dr. Priya Sharma",   "Cardiology",       "Expert in interventional cardiology and heart failure management.",          "12 years", "Tue Thu Sat"),

        # ── Neurology ──
        ("Dr. Rohan Kapoor",   "Neurology",        "Focuses on migraines, epilepsy, stroke, and neurological disorders.",       "10 years", "Mon Tue Thu"),
        ("Dr. Sneha Iyer",     "Neurology",        "Specialist in Parkinson's disease, multiple sclerosis, and nerve pain.",    "8 years",  "Wed Fri Sat"),

        # ── Orthopedics ──
        ("Dr. Vikram Singh",   "Orthopedics",      "Expert in sports injuries, joint replacement, and spinal disorders.",       "14 years", "Mon Wed Fri"),
        ("Dr. Ananya Bose",    "Orthopedics",      "Specializes in fractures, ligament injuries, and physiotherapy planning.", "9 years",  "Tue Thu Sat"),

        # ── Dermatology ──
        ("Dr. Kavita Nair",    "Dermatology",      "Expert in acne, eczema, psoriasis, and cosmetic skin treatments.",         "11 years", "Mon Tue Thu"),
        ("Dr. Rahul Gupta",    "Dermatology",      "Specialist in skin infections, hair loss, and dermatological allergies.",  "7 years",  "Wed Fri Sat"),

        # ── Gastroenterology ──
        ("Dr. Meera Joshi",    "Gastroenterology", "Focuses on digestive disorders, liver disease, and endoscopy.",             "13 years", "Mon Wed Thu"),
        ("Dr. Suresh Pillai",  "Gastroenterology", "Expert in IBS, acid reflux, gallstones, and colon health.",               "10 years", "Tue Fri Sat"),

        # ── General Medicine ──
        ("Dr. Divya Patel",    "General Medicine", "Handles general illnesses, fever, infections, and routine checkups.",      "6 years",  "Mon Tue Wed Thu Fri"),
        ("Dr. Amit Verma",     "General Medicine", "Primary care physician skilled in preventive medicine and wellness.",       "8 years",  "Mon Tue Wed Thu Fri"),

        # ── Psychiatry ──
        ("Dr. Nisha Reddy",    "Psychiatry",       "Specializes in anxiety, depression, PTSD, and mood disorders.",            "12 years", "Mon Wed Fri"),
        ("Dr. Karan Malhotra", "Psychiatry",       "Expert in OCD, schizophrenia, sleep disorders, and cognitive therapy.",   "9 years",  "Tue Thu Sat"),
    ]

    cur.executemany(
        "INSERT INTO doctors (name, specialty, description, experience, available) VALUES (?,?,?,?,?)",
        doctors
    )
    conn.commit()
    print("[DB] Doctors seeded successfully.")


# ──────────────────────────────────────────────
# DOCTOR QUERIES
# ──────────────────────────────────────────────
def get_all_doctors():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM doctors ORDER BY specialty, name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_doctors_by_specialty(specialty: str):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM doctors WHERE LOWER(specialty) = LOWER(?)", (specialty,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_doctor_by_id(doctor_id: int):
    conn = get_connection()
    row  = conn.execute("SELECT * FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ──────────────────────────────────────────────
# APPOINTMENT QUERIES
# ──────────────────────────────────────────────
def book_appointment(patient_name, patient_email, patient_phone,
                     doctor_id, appt_date, appt_time, reason):
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute("""
        INSERT INTO appointments
            (patient_name, patient_email, patient_phone, doctor_id,
             appt_date, appt_time, reason, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'Confirmed')
    """, (patient_name, patient_email, patient_phone,
          doctor_id, appt_date, appt_time, reason))
    conn.commit()
    appt_id = cur.lastrowid
    conn.close()
    return appt_id


def get_appointments_by_email(email: str):
    conn = get_connection()
    rows = conn.execute("""
        SELECT a.*, d.name AS doctor_name, d.specialty
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        WHERE LOWER(a.patient_email) = LOWER(?)
        ORDER BY a.appt_date DESC
    """, (email,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_appointments():
    conn = get_connection()
    rows = conn.execute("""
        SELECT a.*, d.name AS doctor_name, d.specialty
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        ORDER BY a.appt_date DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]