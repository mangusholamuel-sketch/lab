"""
Sebei College Tegres — Database Setup & Seed Script
Run once to create all tables and insert sample data.
Safe to re-run: uses CREATE TABLE IF NOT EXISTS and INSERT ... ON CONFLICT DO NOTHING.
"""

import os
import hashlib
import psycopg2
import psycopg2.extras

DATABASE_URL = os.environ["DATABASE_URL"]


def get_db():
    return psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor)


def hp(password: str) -> str:
    """SHA-256 password hash."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


SCHEMA = """
-- Users (authentication + profiles for all roles)
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(50)  NOT NULL DEFAULT 'student',
    full_name     VARCHAR(255),
    phone         VARCHAR(50),
    created_at    TIMESTAMPTZ DEFAULT NOW()
);

-- Students (extra academic info linked to a user)
CREATE TABLE IF NOT EXISTS students (
    id             SERIAL PRIMARY KEY,
    user_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    student_number VARCHAR(100) UNIQUE NOT NULL,
    date_of_birth  DATE,
    class_level    VARCHAR(20),
    created_at     TIMESTAMPTZ DEFAULT NOW()
);

-- Subjects
CREATE TABLE IF NOT EXISTS subjects (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    code VARCHAR(50),
    UNIQUE (name)
);

-- School fees per student per term
CREATE TABLE IF NOT EXISTS fees (
    id           SERIAL PRIMARY KEY,
    student_id   INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    term         VARCHAR(100),
    amount_due   NUMERIC(12,2) DEFAULT 0,
    amount_paid  NUMERIC(12,2) DEFAULT 0,
    due_date     DATE,
    created_at   TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (student_id, term)
);

-- Daily attendance records
CREATE TABLE IF NOT EXISTS attendance (
    id           SERIAL PRIMARY KEY,
    student_id   INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    class_id     INTEGER DEFAULT 1,
    date         DATE NOT NULL,
    status       VARCHAR(50) NOT NULL CHECK (status IN ('present','absent','tardy','excused')),
    recorded_by  INTEGER REFERENCES users(id),
    created_at   TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (student_id, date, class_id)
);

-- Report cards (one row per student × subject × term × year)
CREATE TABLE IF NOT EXISTS report_cards (
    id             SERIAL PRIMARY KEY,
    student_id     INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject_id     INTEGER REFERENCES subjects(id),
    term           VARCHAR(50),
    academic_year  INTEGER,
    ca_score       NUMERIC(5,2),
    exam_score     NUMERIC(5,2),
    total_score    NUMERIC(5,2),
    letter_grade   VARCHAR(10),
    descriptor     VARCHAR(100),
    graded_by      INTEGER REFERENCES users(id),
    created_at     TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (student_id, subject_id, term, academic_year)
);

-- Announcements
CREATE TABLE IF NOT EXISTS announcements (
    id               SERIAL PRIMARY KEY,
    title            VARCHAR(500) NOT NULL,
    content          TEXT NOT NULL,
    target_audience  VARCHAR(50) DEFAULT 'all',
    created_by       INTEGER REFERENCES users(id),
    created_at       TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (title, target_audience)
);

-- Gallery photos
CREATE TABLE IF NOT EXISTS gallery (
    id           SERIAL PRIMARY KEY,
    filename     VARCHAR(500) NOT NULL,
    caption      VARCHAR(500),
    uploaded_by  INTEGER REFERENCES users(id),
    created_at   TIMESTAMPTZ DEFAULT NOW()
);
"""


def compute_grade(total: float):
    if total >= 75: return "D1", "Distinction"
    if total >= 70: return "D2", "Distinction"
    if total >= 65: return "C3", "Credit"
    if total >= 60: return "C4", "Credit"
    if total >= 55: return "C5", "Credit"
    if total >= 50: return "C6", "Credit"
    if total >= 45: return "P7", "Pass"
    if total >= 40: return "P8", "Pass"
    return "F9", "Fail"


def seed(cur):
    print("  → Seeding users …")
    users = [
        ("admin@sebei.edu",      hp("sebei"),       "admin",   "Administrator",        "+256 700 000001"),
        ("john.okello@sebei.edu",hp("student123"),  "student", "Okello John",          "+256 712 000001"),
        ("alice.chemutai@sebei.edu", hp("student123"), "student", "Chemutai Alice",    "+256 712 000002"),
        ("mark.simiyu@sebei.edu",hp("student123"),  "student", "Simiyu Mark",          "+256 712 000003"),
        ("robert.taylor@sebei.edu",  hp("staff123"),  "staff",  "Prof. Robert Taylor", "+256 700 000002"),
        ("sarah.nakato@sebei.edu",   hp("staff123"),  "staff",  "Ms. Sarah Nakato",    "+256 700 000003"),
        ("parent1@sebei.edu",    hp("parent123"),   "parent",  "Okello Senior",        "+256 701 000001"),
    ]
    user_ids = {}
    for email, pwd, role, name, phone in users:
        cur.execute("""
            INSERT INTO users (email, password_hash, role, full_name, phone)
            VALUES (%s,%s,%s,%s,%s)
            ON CONFLICT (email) DO UPDATE
               SET password_hash = EXCLUDED.password_hash,
                   full_name = EXCLUDED.full_name
            RETURNING id, email
        """, (email, pwd, role, name, phone))
        row = cur.fetchone()
        user_ids[email] = row["id"]
    print(f"    ✓ {len(users)} users ready")

    print("  → Seeding students …")
    student_data = [
        ("john.okello@sebei.edu",     "SCT/2026/001", "2009-04-12", "S5"),
        ("alice.chemutai@sebei.edu",  "SCT/2026/002", "2009-08-22", "S5"),
        ("simiyu.mark@sebei.edu",     "SCT/2026/003", "2010-01-05", "S4"),
    ]
    # Use actual email keys that exist in users
    student_data = [
        ("john.okello@sebei.edu",    "SCT/2026/001", "2009-04-12", "S5"),
        ("alice.chemutai@sebei.edu", "SCT/2026/002", "2009-08-22", "S5"),
        ("mark.simiyu@sebei.edu",    "SCT/2026/003", "2010-01-05", "S4"),
    ]
    student_ids = {}
    for email, sno, dob, cls in student_data:
        uid = user_ids[email]
        cur.execute("""
            INSERT INTO students (user_id, student_number, date_of_birth, class_level)
            VALUES (%s,%s,%s,%s)
            ON CONFLICT (student_number) DO UPDATE SET class_level = EXCLUDED.class_level
            RETURNING id, student_number
        """, (uid, sno, dob, cls))
        row = cur.fetchone()
        student_ids[sno] = row["id"]
    print(f"    ✓ {len(student_data)} students ready")

    print("  → Seeding subjects …")
    subs = [
        ("Mathematics",       "MTH"),
        ("English Language",  "ENG"),
        ("Physics",           "PHY"),
        ("Chemistry",         "CHE"),
        ("Biology",           "BIO"),
        ("History",           "HIS"),
        ("Geography",         "GEO"),
        ("Computer Studies",  "CMP"),
    ]
    subject_ids = {}
    for name, code in subs:
        cur.execute("""
            INSERT INTO subjects (name, code) VALUES (%s,%s)
            ON CONFLICT DO NOTHING
            RETURNING id, name
        """, (name, code))
        row = cur.fetchone()
        if row:
            subject_ids[name] = row["id"]
        else:
            cur.execute("SELECT id FROM subjects WHERE name = %s", (name,))
            subject_ids[name] = cur.fetchone()["id"]
    print(f"    ✓ {len(subs)} subjects ready")

    print("  → Seeding fees …")
    fees = [
        ("SCT/2026/001", "Term 1 2026", 850000, 850000, "2026-02-01"),
        ("SCT/2026/001", "Term 2 2026", 850000, 850000, "2026-05-15"),
        ("SCT/2026/001", "Term 3 2026", 850000,       0, "2026-08-31"),
        ("SCT/2026/002", "Term 1 2026", 850000, 850000, "2026-02-01"),
        ("SCT/2026/002", "Term 2 2026", 850000, 500000, "2026-05-15"),
        ("SCT/2026/003", "Term 1 2026", 750000, 750000, "2026-02-01"),
        ("SCT/2026/003", "Term 2 2026", 750000,       0, "2026-05-15"),
    ]
    for sno, term, due, paid, ddate in fees:
        sid = student_ids[sno]
        cur.execute("""
            INSERT INTO fees (student_id, term, amount_due, amount_paid, due_date)
            VALUES (%s,%s,%s,%s,%s)
            ON CONFLICT DO NOTHING
        """, (sid, term, due, paid, ddate))
    print(f"    ✓ {len(fees)} fee records ready")

    print("  → Seeding attendance …")
    from datetime import date, timedelta
    att_data = []
    base = date(2026, 6, 1)
    statuses_cycle = ["present","present","present","present","absent","present","present","tardy","present","present"]
    for sno, sid in student_ids.items():
        for i in range(20):
            d = base + timedelta(days=i)
            if d.weekday() < 5:  # Mon–Fri only
                st = statuses_cycle[i % len(statuses_cycle)]
                att_data.append((sid, d.isoformat(), st))
    for sid, d, st in att_data:
        cur.execute("""
            INSERT INTO attendance (student_id, class_id, date, status)
            VALUES (%s, 1, %s, %s)
            ON CONFLICT (student_id, date, class_id) DO NOTHING
        """, (sid, d, st))
    print(f"    ✓ {len(att_data)} attendance records ready")

    print("  → Seeding report cards …")
    grade_data = [
        # (student_no, subject, term, year, ca, exam)
        ("SCT/2026/001", "Mathematics",      "Term 1", 2026, 17, 72),
        ("SCT/2026/001", "English Language", "Term 1", 2026, 18, 74),
        ("SCT/2026/001", "Physics",          "Term 1", 2026, 16, 70),
        ("SCT/2026/001", "Chemistry",        "Term 1", 2026, 15, 68),
        ("SCT/2026/001", "Mathematics",      "Term 2", 2026, 18, 74),
        ("SCT/2026/001", "English Language", "Term 2", 2026, 19, 75),
        ("SCT/2026/002", "Mathematics",      "Term 1", 2026, 14, 62),
        ("SCT/2026/002", "English Language", "Term 1", 2026, 16, 65),
        ("SCT/2026/002", "Physics",          "Term 1", 2026, 13, 58),
        ("SCT/2026/003", "Mathematics",      "Term 1", 2026, 12, 55),
        ("SCT/2026/003", "Biology",          "Term 1", 2026, 15, 61),
    ]
    admin_id = user_ids["admin@sebei.edu"]
    for sno, subj, term, yr, ca, exam in grade_data:
        sid  = student_ids[sno]
        subid = subject_ids[subj]
        total = ca + exam
        grade, desc = compute_grade(total)
        cur.execute("""
            INSERT INTO report_cards
              (student_id, subject_id, term, academic_year, ca_score, exam_score,
               total_score, letter_grade, descriptor, graded_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT DO NOTHING
        """, (sid, subid, term, yr, ca, exam, total, grade, desc, admin_id))
    print(f"    ✓ {len(grade_data)} report card entries ready")

    print("  → Seeding announcements …")
    ann = [
        ("End of Term 2 Exams", "Final examinations for Term 2 begin July 7, 2026. All students must review the timetable posted on the school notice board and arrive 15 minutes early.", "all", admin_id),
        ("Science Fair Winners", "Congratulations to all participants of the regional science fair held in Mbale. Results are available from the academics office.", "students", admin_id),
        ("Library Extended Hours", "The school library will be open from 7 AM to 8 PM during the examination period to support student revision.", "all", admin_id),
        ("Term 3 Fee Reminder", "Term 3 fees are due by 31 August 2026. Parents are encouraged to contact the bursar's office to arrange payment plans where necessary.", "parents", admin_id),
        ("Staff Meeting Notice", "A mandatory staff meeting is scheduled for Friday, July 10 at 3:30 PM in the main conference room.", "staff", admin_id),
    ]
    for title, content, audience, cby in ann:
        cur.execute("""
            INSERT INTO announcements (title, content, target_audience, created_by)
            VALUES (%s,%s,%s,%s)
            ON CONFLICT DO NOTHING
        """, (title, content, audience, cby))
    print(f"    ✓ {len(ann)} announcements ready")


# Unique constraints to add if they don't exist yet
CONSTRAINTS = [
    ("subjects_name_key",
     "ALTER TABLE subjects ADD CONSTRAINT subjects_name_key UNIQUE (name)"),
    ("fees_student_id_term_key",
     "ALTER TABLE fees ADD CONSTRAINT fees_student_id_term_key UNIQUE (student_id, term)"),
    ("report_cards_student_id_subject_id_term_academic_year_key",
     "ALTER TABLE report_cards ADD CONSTRAINT "
     "report_cards_student_id_subject_id_term_academic_year_key "
     "UNIQUE (student_id, subject_id, term, academic_year)"),
    ("announcements_title_target_audience_key",
     "ALTER TABLE announcements ADD CONSTRAINT "
     "announcements_title_target_audience_key UNIQUE (title, target_audience)"),
]


def apply_constraints(conn):
    for name, sql in CONSTRAINTS:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM pg_constraint WHERE conname = %s", (name,))
        if cur.fetchone():
            print(f"    · constraint {name} already exists")
        else:
            cur.execute(sql)
            conn.commit()
            print(f"    ✓ added constraint {name}")


def main():
    print("Connecting to database …")
    conn = get_db()
    cur  = conn.cursor()

    print("Creating schema …")
    cur.execute(SCHEMA)
    conn.commit()

    print("Applying constraint migrations …")
    apply_constraints(conn)

    print("Seeding sample data …")
    cur = conn.cursor()
    seed(cur)

    conn.commit()
    conn.close()
    print("\n✅ Database setup complete!\n")
    print("  Login credentials:")
    print("  ─────────────────────────────────────")
    print("  Admin   : admin@sebei.edu        / sebei")
    print("  Student : john.okello@sebei.edu  / student123")
    print("  Student : alice.chemutai@sebei.edu / student123")
    print("  Staff   : robert.taylor@sebei.edu / staff123")
    print("  Parent  : parent1@sebei.edu      / parent123")
    print("  ─────────────────────────────────────")


if __name__ == "__main__":
    main()
