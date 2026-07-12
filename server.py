"""
Sebei College Tegres — Flask Backend API
Serves both the static HTML files and the /api/* REST endpoints.
Uses Replit's built-in PostgreSQL via DATABASE_URL.
"""

import os
import uuid
import hashlib
import secrets
import json
from datetime import datetime, date
from functools import wraps

import psycopg2
import psycopg2.extras
from flask import Flask, request, jsonify, send_from_directory, send_file
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder=".")
app.secret_key = os.environ.get("SESSION_SECRET", "sebei-dev-secret-2026")

# ── File upload config ────────────────────────────────────────────────────────
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
MAX_UPLOAD_MB = 8
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# ── In-memory token store (persists until server restart) ──────────────────────
_sessions: dict[str, dict] = {}


# ── DB helper ─────────────────────────────────────────────────────────────────
def get_db():
    conn = psycopg2.connect(
        os.environ["DATABASE_URL"],
        cursor_factory=psycopg2.extras.RealDictCursor
    )
    conn.autocommit = False
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


# ── Auth helpers ──────────────────────────────────────────────────────────────
def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization", "").replace("Bearer ", "").strip()
        if not token or token not in _sessions:
            return jsonify({"error": "Unauthorized — please log in"}), 401
        request.current_user = _sessions[token]
        return f(*args, **kwargs)
    return decorated


def require_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization", "").replace("Bearer ", "").strip()
        if not token or token not in _sessions:
            return jsonify({"error": "Unauthorized"}), 401
        user = _sessions[token]
        if user["role"] != "admin":
            return jsonify({"error": "Admin access required"}), 403
        request.current_user = user
        return f(*args, **kwargs)
    return decorated


# ── Grade calculator (Uganda UNEB) ───────────────────────────────────────────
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


# ── JSON serialiser that handles dates ───────────────────────────────────────
class DateEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        return super().default(obj)


def ok(data):
    return app.response_class(
        json.dumps(data, cls=DateEncoder),
        mimetype="application/json",
        status=200
    )


# ════════════════════════════════════════════════════════════════════════════════
# AUTH
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/auth/login", methods=["POST"])
def login():
    body = request.get_json(force=True) or {}
    email    = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, email, role, full_name, phone FROM users WHERE email = %s AND password_hash = %s",
            (email, hash_password(password))
        )
        row = cur.fetchone()
    finally:
        conn.close()

    if not row:
        return jsonify({"error": "Invalid email or password"}), 401

    token = secrets.token_urlsafe(40)
    user  = dict(row)
    _sessions[token] = user

    return ok({"token": token, "user": user})


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    token = request.headers.get("Authorization", "").replace("Bearer ", "").strip()
    _sessions.pop(token, None)
    return ok({"message": "Logged out"})


@app.route("/api/auth/me", methods=["GET"])
@require_auth
def me():
    return ok({"user": request.current_user})


# ════════════════════════════════════════════════════════════════════════════════
# DASHBOARD
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/dashboard/stats", methods=["GET"])
@require_admin
def dashboard_stats():
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) AS n FROM students")
        students = cur.fetchone()["n"]

        cur.execute("SELECT COUNT(*) AS n FROM users WHERE role = 'staff'")
        staff = cur.fetchone()["n"]

        cur.execute("SELECT COALESCE(SUM(amount_due), 0) AS total FROM fees")
        fees_total = float(cur.fetchone()["total"])

        cur.execute("SELECT COUNT(*) AS n FROM attendance")
        attendance = cur.fetchone()["n"]
    finally:
        conn.close()

    return ok({
        "students":   students,
        "staff":      staff,
        "fees_total": fees_total,
        "attendance": attendance
    })


# ════════════════════════════════════════════════════════════════════════════════
# STUDENTS
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/students", methods=["GET"])
@require_admin
def list_students():
    search = (request.args.get("search") or "").strip()
    conn = get_db()
    try:
        cur = conn.cursor()
        if search:
            cur.execute("""
                SELECT s.id, s.student_number, s.class_level, s.date_of_birth,
                       u.full_name, u.email, u.phone, u.created_at
                FROM students s
                JOIN users u ON u.id = s.user_id
                WHERE LOWER(u.full_name) LIKE %s OR LOWER(s.student_number) LIKE %s
                ORDER BY u.full_name
            """, (f"%{search.lower()}%", f"%{search.lower()}%"))
        else:
            cur.execute("""
                SELECT s.id, s.student_number, s.class_level, s.date_of_birth,
                       u.full_name, u.email, u.phone, u.created_at
                FROM students s
                JOIN users u ON u.id = s.user_id
                ORDER BY u.full_name
            """)
        rows = cur.fetchall()
    finally:
        conn.close()
    return ok([dict(r) for r in rows])


@app.route("/api/students", methods=["POST"])
@require_admin
def register_student():
    body = request.get_json(force=True) or {}
    required = ["full_name", "email", "student_number", "class_level"]
    for f in required:
        if not body.get(f):
            return jsonify({"error": f"'{f}' is required"}), 400

    password = body.get("password") or "TempPass2026!"
    conn = get_db()
    try:
        cur = conn.cursor()

        # Check duplicate email
        cur.execute("SELECT id FROM users WHERE email = %s", (body["email"].lower(),))
        if cur.fetchone():
            return jsonify({"error": "Email already registered"}), 409

        # Check duplicate student number
        cur.execute("SELECT id FROM students WHERE student_number = %s", (body["student_number"],))
        if cur.fetchone():
            return jsonify({"error": "Student number already in use"}), 409

        # Create user account
        cur.execute("""
            INSERT INTO users (email, password_hash, role, full_name, phone)
            VALUES (%s, %s, 'student', %s, %s)
            RETURNING id
        """, (
            body["email"].lower(),
            hash_password(password),
            body["full_name"],
            body.get("phone") or None
        ))
        user_id = cur.fetchone()["id"]

        # Create student record
        cur.execute("""
            INSERT INTO students (user_id, student_number, date_of_birth, class_level)
            VALUES (%s, %s, %s, %s)
            RETURNING id
        """, (
            user_id,
            body["student_number"],
            body.get("date_of_birth") or None,
            body["class_level"]
        ))
        student_id = cur.fetchone()["id"]
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

    return ok({"message": "Student registered", "student_id": student_id, "user_id": user_id}), 201


@app.route("/api/students/<int:sid>", methods=["DELETE"])
@require_admin
def delete_student(sid):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM students WHERE id = %s", (sid,))
        row = cur.fetchone()
        if not row:
            return jsonify({"error": "Not found"}), 404
        cur.execute("DELETE FROM students WHERE id = %s", (sid,))
        cur.execute("DELETE FROM users WHERE id = %s", (row["user_id"],))
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
    return ok({"message": "Student deleted"})


# ════════════════════════════════════════════════════════════════════════════════
# FEES
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/fees", methods=["GET"])
@require_auth
def list_fees():
    student_id = request.args.get("student_id")
    conn = get_db()
    try:
        cur = conn.cursor()
        if student_id:
            cur.execute("""
                SELECT f.*, u.full_name, s.student_number
                FROM fees f
                JOIN students s ON s.id = f.student_id
                JOIN users u ON u.id = s.user_id
                WHERE f.student_id = %s
                ORDER BY f.created_at DESC
            """, (student_id,))
        else:
            cur.execute("""
                SELECT f.*, u.full_name, s.student_number
                FROM fees f
                JOIN students s ON s.id = f.student_id
                JOIN users u ON u.id = s.user_id
                ORDER BY f.created_at DESC
            """)
        rows = cur.fetchall()
    finally:
        conn.close()
    return ok([dict(r) for r in rows])


@app.route("/api/fees", methods=["POST"])
@require_admin
def add_fee():
    body = request.get_json(force=True) or {}
    required = ["student_id", "term", "amount_due"]
    for f in required:
        if body.get(f) is None:
            return jsonify({"error": f"'{f}' is required"}), 400

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO fees (student_id, term, amount_due, amount_paid, due_date)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """, (
            body["student_id"],
            body["term"],
            float(body["amount_due"]),
            float(body.get("amount_paid") or 0),
            body.get("due_date") or None
        ))
        fee_id = cur.fetchone()["id"]
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
    return ok({"message": "Fee record saved", "fee_id": fee_id}), 201


@app.route("/api/fees/<int:fid>", methods=["PATCH"])
@require_admin
def update_fee(fid):
    body = request.get_json(force=True) or {}
    conn = get_db()
    try:
        cur = conn.cursor()
        if "amount_paid" in body:
            cur.execute("UPDATE fees SET amount_paid = %s WHERE id = %s",
                        (float(body["amount_paid"]), fid))
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
    return ok({"message": "Fee updated"})


# ════════════════════════════════════════════════════════════════════════════════
# STAFF
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/staff", methods=["GET"])
@require_admin
def list_staff():
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id, full_name, email, phone, role, created_at
            FROM users WHERE role IN ('staff', 'admin')
            ORDER BY role DESC, full_name
        """)
        rows = cur.fetchall()
    finally:
        conn.close()
    return ok([dict(r) for r in rows])


@app.route("/api/staff", methods=["POST"])
@require_admin
def add_staff():
    body = request.get_json(force=True) or {}
    required = ["full_name", "email"]
    for f in required:
        if not body.get(f):
            return jsonify({"error": f"'{f}' is required"}), 400

    password = body.get("password") or "StaffPass2026!"
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE email = %s", (body["email"].lower(),))
        if cur.fetchone():
            return jsonify({"error": "Email already registered"}), 409

        cur.execute("""
            INSERT INTO users (email, password_hash, role, full_name, phone)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
        """, (
            body["email"].lower(),
            hash_password(password),
            body.get("role") or "staff",
            body["full_name"],
            body.get("phone") or None
        ))
        uid = cur.fetchone()["id"]
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
    return ok({"message": "Staff added", "user_id": uid}), 201


# ════════════════════════════════════════════════════════════════════════════════
# ATTENDANCE
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/attendance", methods=["GET"])
@require_auth
def list_attendance():
    student_id = request.args.get("student_id")
    conn = get_db()
    try:
        cur = conn.cursor()
        if student_id:
            cur.execute("""
                SELECT a.*, u.full_name, s.student_number
                FROM attendance a
                JOIN students s ON s.id = a.student_id
                JOIN users u ON u.id = s.user_id
                WHERE a.student_id = %s
                ORDER BY a.date DESC LIMIT 100
            """, (student_id,))
        else:
            cur.execute("""
                SELECT a.*, u.full_name, s.student_number
                FROM attendance a
                JOIN students s ON s.id = a.student_id
                JOIN users u ON u.id = s.user_id
                ORDER BY a.date DESC LIMIT 100
            """)
        rows = cur.fetchall()
    finally:
        conn.close()
    return ok([dict(r) for r in rows])


@app.route("/api/attendance", methods=["POST"])
@require_admin
def record_attendance():
    body = request.get_json(force=True) or {}
    required = ["student_id", "date", "status"]
    for f in required:
        if not body.get(f):
            return jsonify({"error": f"'{f}' is required"}), 400

    valid_statuses = {"present", "absent", "tardy", "excused"}
    if body["status"] not in valid_statuses:
        return jsonify({"error": f"status must be one of: {', '.join(valid_statuses)}"}), 400

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO attendance (student_id, class_id, date, status, recorded_by)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (student_id, date, class_id) DO UPDATE
               SET status = EXCLUDED.status, recorded_by = EXCLUDED.recorded_by
            RETURNING id
        """, (
            body["student_id"],
            body.get("class_id") or 1,
            body["date"],
            body["status"],
            request.current_user["id"]
        ))
        att_id = cur.fetchone()["id"]
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
    return ok({"message": "Attendance recorded", "id": att_id}), 201


# ════════════════════════════════════════════════════════════════════════════════
# REPORT CARDS
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/report-cards", methods=["GET"])
@require_auth
def list_report_cards():
    student_id = request.args.get("student_id")
    conn = get_db()
    try:
        cur = conn.cursor()
        if student_id:
            cur.execute("""
                SELECT rc.*, u.full_name, s.student_number, sub.name AS subject_name
                FROM report_cards rc
                JOIN students s ON s.id = rc.student_id
                JOIN users u ON u.id = s.user_id
                LEFT JOIN subjects sub ON sub.id = rc.subject_id
                WHERE rc.student_id = %s
                ORDER BY rc.academic_year DESC, rc.term, sub.name
            """, (student_id,))
        else:
            cur.execute("""
                SELECT rc.*, u.full_name, s.student_number, sub.name AS subject_name
                FROM report_cards rc
                JOIN students s ON s.id = rc.student_id
                JOIN users u ON u.id = s.user_id
                LEFT JOIN subjects sub ON sub.id = rc.subject_id
                ORDER BY rc.created_at DESC
            """)
        rows = cur.fetchall()
    finally:
        conn.close()
    return ok([dict(r) for r in rows])


@app.route("/api/report-cards", methods=["POST"])
@require_admin
def add_report_card():
    body = request.get_json(force=True) or {}
    required = ["student_id", "subject_id", "term", "academic_year", "ca_score", "exam_score"]
    for f in required:
        if body.get(f) is None:
            return jsonify({"error": f"'{f}' is required"}), 400

    ca   = float(body["ca_score"])
    exam = float(body["exam_score"])
    if ca < 0 or ca > 20:
        return jsonify({"error": "CA score must be 0–20"}), 400
    if exam < 0 or exam > 80:
        return jsonify({"error": "Exam score must be 0–80"}), 400

    total = ca + exam
    grade, descriptor = compute_grade(total)

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO report_cards
              (student_id, subject_id, term, academic_year, ca_score, exam_score,
               total_score, letter_grade, descriptor, graded_by)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING id
        """, (
            body["student_id"], body["subject_id"],
            body["term"], int(body["academic_year"]),
            ca, exam, total, grade, descriptor,
            request.current_user["id"]
        ))
        rc_id = cur.fetchone()["id"]
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
    return ok({"message": "Report card saved", "id": rc_id, "grade": grade, "total": total}), 201


# ════════════════════════════════════════════════════════════════════════════════
# ANNOUNCEMENTS
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/announcements", methods=["GET"])
@require_auth
def list_announcements():
    audience = request.args.get("audience")
    conn = get_db()
    try:
        cur = conn.cursor()
        if audience:
            cur.execute("""
                SELECT a.*, u.full_name AS author
                FROM announcements a
                LEFT JOIN users u ON u.id = a.created_by
                WHERE a.target_audience IN ('all', %s)
                ORDER BY a.created_at DESC LIMIT 50
            """, (audience,))
        else:
            cur.execute("""
                SELECT a.*, u.full_name AS author
                FROM announcements a
                LEFT JOIN users u ON u.id = a.created_by
                ORDER BY a.created_at DESC LIMIT 50
            """)
        rows = cur.fetchall()
    finally:
        conn.close()
    return ok([dict(r) for r in rows])


@app.route("/api/announcements", methods=["POST"])
@require_admin
def post_announcement():
    body = request.get_json(force=True) or {}
    if not body.get("title") or not body.get("content"):
        return jsonify({"error": "title and content are required"}), 400

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO announcements (title, content, target_audience, created_by)
            VALUES (%s, %s, %s, %s) RETURNING id
        """, (
            body["title"], body["content"],
            body.get("target_audience") or "all",
            request.current_user["id"]
        ))
        ann_id = cur.fetchone()["id"]
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
    return ok({"message": "Announcement posted", "id": ann_id}), 201


@app.route("/api/announcements/<int:aid>", methods=["DELETE"])
@require_admin
def delete_announcement(aid):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM announcements WHERE id = %s", (aid,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
    return ok({"message": "Deleted"})


# ════════════════════════════════════════════════════════════════════════════════
# SUBJECTS
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/subjects", methods=["GET"])
@require_auth
def list_subjects():
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM subjects ORDER BY name")
        rows = cur.fetchall()
    finally:
        conn.close()
    return ok([dict(r) for r in rows])


# ════════════════════════════════════════════════════════════════════════════════
# HEALTH CHECK & STATIC FILES
# ════════════════════════════════════════════════════════════════════════════════

# ════════════════════════════════════════════════════════════════════════════════
# GALLERY
# ════════════════════════════════════════════════════════════════════════════════

@app.route("/api/gallery", methods=["GET"])
def list_gallery():
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("""
        SELECT g.id, g.filename, g.caption, g.created_at,
               u.full_name AS uploaded_by
        FROM gallery g
        LEFT JOIN users u ON u.id = g.uploaded_by
        ORDER BY g.created_at DESC
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return ok(rows)


@app.route("/api/gallery", methods=["POST"])
@require_admin
def upload_photo():
    if "photo" not in request.files:
        return jsonify({"error": "No file part — field name must be 'photo'"}), 400
    file = request.files["photo"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "File type not allowed. Use JPG, PNG, GIF or WebP"}), 400

    file.seek(0, 2)
    size = file.tell()
    file.seek(0)
    if size > MAX_UPLOAD_MB * 1024 * 1024:
        return jsonify({"error": f"File too large (max {MAX_UPLOAD_MB} MB)"}), 400

    caption  = (request.form.get("caption") or "").strip() or None
    ext      = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(UPLOAD_FOLDER, filename))

    conn = get_db()
    cur  = conn.cursor()
    cur.execute(
        "INSERT INTO gallery (filename, caption, uploaded_by) VALUES (%s, %s, %s) RETURNING id, created_at",
        (filename, caption, request.current_user["id"])
    )
    row = cur.fetchone()
    conn.commit()
    conn.close()
    return ok({"id": row["id"], "filename": filename, "caption": caption,
               "created_at": row["created_at"],
               "uploaded_by": request.current_user.get("full_name")})


@app.route("/api/gallery/<int:gid>", methods=["DELETE"])
@require_admin
def delete_photo(gid):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT filename FROM gallery WHERE id = %s", (gid,))
    row  = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Photo not found"}), 404
    path = os.path.join(UPLOAD_FOLDER, row["filename"])
    if os.path.exists(path):
        os.remove(path)
    cur.execute("DELETE FROM gallery WHERE id = %s", (gid,))
    conn.commit()
    conn.close()
    return ok({"deleted": gid})


@app.route("/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route("/api/health")
def health():
    try:
        conn = get_db()
        conn.cursor().execute("SELECT 1")
        conn.close()
        return ok({"status": "ok", "db": "connected"})
    except Exception as e:
        return jsonify({"status": "error", "db": str(e)}), 500


@app.route("/", defaults={"path": "index.html"})
@app.route("/<path:path>")
def static_files(path):
    if path.startswith("api/"):
        return jsonify({"error": "Not found"}), 404
    base = os.path.dirname(os.path.abspath(__file__))
    full = os.path.join(base, path)
    if os.path.isfile(full):
        return send_from_directory(base, path)
    return send_from_directory(base, "index.html"), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
