import csv
import hashlib
from pathlib import Path

from Database import init_db, get_connection


CSV_PATH = Path(__file__).resolve().parent / "data" / "doctors.csv"

EXPECTED_ROWS = 364

REQUIRED_COLUMNS = [
    "Name of doctor",
    "Current place of operation",
    "Speciality",
    "Qualification",
    "Source URL",
    "Pros & cons (public evidence)",
    "Public rating (/5)"
]


def parse_rating(value):
    """
    Return a numeric rating when available.
    Preserve non-standard ratings separately.
    """
    raw = str(value or "").strip()

    if not raw:
        return None, "Not provided"

    try:
        rating = float(raw)

        if 0 <= rating <= 5:
            return rating, raw

    except ValueError:
        pass

    return None, raw


def make_dataset_key(index, name, specialty, location, source):
    """
    Stable key for repeat imports.
    Includes row position so records with duplicate doctor names
    are not accidentally merged.
    """
    text = "|".join([
        str(index),
        name.casefold(),
        specialty.casefold(),
        location.casefold(),
        source.casefold()
    ])

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_csv():
    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"Could not find {CSV_PATH}\n"
            "Please export the Doctors worksheet as data/doctors.csv."
        )

    with open(CSV_PATH, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV file is empty or has no headers.")

        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames)

        if missing:
            raise ValueError(f"Missing CSV columns: {sorted(missing)}")

        records = []

        for row in reader:
            clean_row = {
                key: str(row.get(key) or "").strip()
                for key in REQUIRED_COLUMNS
            }

            if not any(clean_row.values()):
                continue

            for key in REQUIRED_COLUMNS:
                if not clean_row[key]:
                    raise ValueError(
                        f"Missing value in column '{key}'. "
                        f"Check CSV row {reader.line_num}."
                    )

            records.append(clean_row)

    if len(records) != EXPECTED_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_ROWS} doctor records, "
            f"but found {len(records)}. "
            "Check that you exported the Doctors sheet correctly."
        )

    return records


def import_doctors():
    print("\n[IMPORT] Initializing database...")
    init_db()

    print("[IMPORT] Reading CSV...")
    records = read_csv()

    print(f"[IMPORT] Found {len(records)} doctor records.")

    conn = get_connection()
    cur = conn.cursor()

    inserted = 0
    updated = 0

    try:
        cur.execute("BEGIN")

        # Archive previous records without deleting appointment history.
        cur.execute("UPDATE doctors SET is_active = 0")

        for index, row in enumerate(records, start=1):

            name = row["Name of doctor"]
            location = row["Current place of operation"]
            specialty = row["Speciality"]
            qualification = row["Qualification"]
            source_url = row["Source URL"]
            pros_cons = row["Pros & cons (public evidence)"]
            rating_raw = row["Public rating (/5)"]

            rating, rating_label = parse_rating(rating_raw)

            dataset_key = make_dataset_key(
                index,
                name,
                specialty,
                location,
                source_url
            )

            existing = cur.execute("""
                SELECT id
                FROM doctors
                WHERE dataset_key = ?
                LIMIT 1
            """, (dataset_key,)).fetchone()

            values = (
                name,
                specialty,
                pros_cons,       # Legacy description field
                "",              # Experience not separately supplied
                "",              # Availability not separately supplied
                location,
                qualification,
                source_url,
                pros_cons,
                rating,
                rating_label,
                "west_bengal_364",
                dataset_key,
                1
            )

            if existing:
                cur.execute("""
                    UPDATE doctors
                    SET
                        name = ?,
                        specialty = ?,
                        description = ?,
                        experience = ?,
                        available = ?,
                        location = ?,
                        qualification = ?,
                        source_url = ?,
                        pros_cons = ?,
                        rating = ?,
                        rating_label = ?,
                        directory_source = ?,
                        dataset_key = ?,
                        is_active = ?
                    WHERE id = ?
                """, values + (existing["id"],))

                updated += 1

            else:
                cur.execute("""
                    INSERT INTO doctors (
                        name,
                        specialty,
                        description,
                        experience,
                        available,
                        location,
                        qualification,
                        source_url,
                        pros_cons,
                        rating,
                        rating_label,
                        directory_source,
                        dataset_key,
                        is_active
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, values)

                inserted += 1

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    print("\n========== IMPORT SUMMARY ==========")
    print(f"Records read   : {len(records)}")
    print(f"New records    : {inserted}")
    print(f"Updated records: {updated}")

    conn = get_connection()

    active_count = conn.execute("""
        SELECT COUNT(*)
        FROM doctors
        WHERE is_active = 1
    """).fetchone()[0]

    conn.close()

    print(f"Active doctors : {active_count}")
    print("====================================\n")


if __name__ == "__main__":
    import_doctors()