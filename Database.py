
import sqlite3
from pathlib import Path

# Always use the database located beside Database.py
DB_PATH = Path(__file__).resolve().parent / "clinic.db"


# ==========================================
# 1. DATABASE CONNECTION
# ==========================================

def get_connection():
    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==========================================
# 2. INITIALIZE DATABASE
# ==========================================

def init_db():

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            description TEXT,
            experience TEXT,
            available TEXT,

            location TEXT,
            qualification TEXT,
            source_url TEXT,
            pros_cons TEXT,
            rating REAL,
            rating_label TEXT,

            directory_source TEXT NOT NULL DEFAULT 'legacy',
            dataset_key TEXT,
            is_active INTEGER NOT NULL DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            patient_email TEXT NOT NULL,
            patient_phone TEXT,
            doctor_id INTEGER NOT NULL,
            appt_date TEXT NOT NULL,
            appt_time TEXT NOT NULL,
            reason TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        )
    """)

    # Upgrade an existing database without deleting old records
    existing_columns = {
        row["name"]
        for row in cur.execute(
            "PRAGMA table_info(doctors)"
        ).fetchall()
    }

    new_columns = {
        "location": "TEXT",
        "qualification": "TEXT",
        "source_url": "TEXT",
        "pros_cons": "TEXT",
        "rating": "REAL",
        "rating_label": "TEXT",
        "directory_source": "TEXT NOT NULL DEFAULT 'legacy'",
        "dataset_key": "TEXT",
        "is_active": "INTEGER NOT NULL DEFAULT 1"
    }

    for column, definition in new_columns.items():

        if column not in existing_columns:
            cur.execute(
                f"ALTER TABLE doctors ADD COLUMN {column} {definition}"
            )

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_doctors_dataset_key
        ON doctors(dataset_key)
    """)

    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_doctors_active_specialty
        ON doctors(is_active, specialty)
    """)

    conn.commit()
    conn.close()

    print("[DB] Database initialized successfully.")


# ==========================================
# 3. SPECIALTY MATCHING
# ==========================================

SPECIALTY_SEARCH_TERMS = {
    "cardiology": ["cardiology"],
    "neurology": ["neurology"],
    "orthopedics": ["orthoped"],
    "dermatology": ["dermatology"],
    "gastroenterology": ["gastroenterology"],
    "general medicine": ["general medicine", "internal medicine"],
    "psychiatry": ["psychiatry"]
}


# ==========================================
# 4. SEARCH DOCTORS
# ==========================================

def search_doctors(specialty="", location="", q=""):

    conn = get_connection()

    conditions = ["is_active = 1"]
    params = []

    # Specialty filter
    if specialty:

        key = specialty.strip().casefold()

        terms = SPECIALTY_SEARCH_TERMS.get(
            key, [specialty.strip()]
        )

        specialty_conditions = []

        for term in terms:

            specialty_conditions.append(
                "LOWER(COALESCE(specialty, '')) LIKE ?"
            )

            params.append(f"%{term.casefold()}%")

        conditions.append(
            "(" + " OR ".join(specialty_conditions) + ")"
        )

    # Location filter
    if location:

        conditions.append(
            "LOWER(COALESCE(location, '')) LIKE ?"
        )

        params.append(f"%{location.strip().casefold()}%")

    # General search
    if q:

        search_fields = [
            "name",
            "specialty",
            "qualification",
            "location"
        ]

        q_conditions = []

        for field in search_fields:

            q_conditions.append(
                f"LOWER(COALESCE({field}, '')) LIKE ?"
            )

            params.append(f"%{q.strip().casefold()}%")

        conditions.append(
            "(" + " OR ".join(q_conditions) + ")"
        )

    sql = f"""
        SELECT *
        FROM doctors
        WHERE {" AND ".join(conditions)}
        ORDER BY specialty COLLATE NOCASE, name COLLATE NOCASE
    """

    rows = conn.execute(sql, params).fetchall()

    conn.close()

    return [dict(row) for row in rows]


# ==========================================
# 5. DOCTOR RETRIEVAL FUNCTIONS
# ==========================================

def get_all_doctors():
    return search_doctors()


def get_doctors_by_specialty(specialty, location=""):

    return search_doctors(
        specialty=specialty,
        location=location
    )


def get_all_specialties():

    conn = get_connection()

    rows = conn.execute("""
        SELECT DISTINCT specialty
        FROM doctors
        WHERE is_active = 1
        ORDER BY specialty COLLATE NOCASE
    """).fetchall()

    conn.close()

    return [row["specialty"] for row in rows]


def get_doctor_by_id(doctor_id):

    conn = get_connection()

    row = conn.execute("""
        SELECT *
        FROM doctors
        WHERE id = ? AND is_active = 1
    """, (doctor_id,)).fetchone()

    conn.close()

    return dict(row) if row else None


# ==========================================
# 6. APPOINTMENT FUNCTIONS
# ==========================================

def book_appointment(
    patient_name,
    patient_email,
    patient_phone,
    doctor_id,
    appt_date,
    appt_time,
    reason
):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO appointments
        (
            patient_name,
            patient_email,
            patient_phone,
            doctor_id,
            appt_date,
            appt_time,
            reason,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, 'Confirmed')
    """, (
        patient_name,
        patient_email,
        patient_phone,
        doctor_id,
        appt_date,
        appt_time,
        reason
    ))

    conn.commit()

    appt_id = cur.lastrowid

    conn.close()

    return appt_id


def get_appointments_by_email(email):

    conn = get_connection()

    rows = conn.execute("""
        SELECT
            a.*,
            d.name AS doctor_name,
            d.specialty
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        WHERE LOWER(a.patient_email) = LOWER(?)
        ORDER BY a.appt_date DESC
    """, (email,)).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_all_appointments():

    conn = get_connection()

    rows = conn.execute("""
        SELECT
            a.*,
            d.name AS doctor_name,
            d.specialty
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        ORDER BY a.appt_date DESC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]
