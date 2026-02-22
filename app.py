import os
import time
import hmac
import hashlib
import sqlite3
import csv
from datetime import datetime
from flask import Flask, request, render_template, redirect, url_for, send_file

import os
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

app = Flask(__name__)

SECRET_KEY = bytes.fromhex(os.getenv("SECRET_KEY"))
EVENT_ID = "SMU_EVENT_2026"
VALID_WINDOW = 60  # seconds
DB_NAME = "attendance.db"
CSV_FILE = "attendance.csv"

# DATABASE SETUP
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            student_id TEXT,
            email TEXT,
            timestamp INTEGER
        )
    """)
    conn.commit()
    conn.close()

init_db()
def init_csv():
    """Create CSV file with headers if it doesn't exist"""
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Name', 'Student ID', 'Email', 'Timestamp'])

init_csv()

def append_to_csv(name, student_id, email, timestamp):
    """Append attendance record to CSV file"""
    readable_time = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
    with open(CSV_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([name, student_id, email, readable_time])
    print(f"✓ Recorded in CSV: {name}")

# ===== TOKEN VERIFICATION =====
def verify_token(token):
    try:
        event_id, timestamp, signature = token.split(":")
        timestamp = int(timestamp)

        # Expiry check
        if int(time.time()) - timestamp > VALID_WINDOW:
            return False

        # Signature check
        message = f"{event_id}:{timestamp}".encode()
        expected_signature = hmac.new(
            SECRET_KEY,
            message,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected_signature, signature):
            return False

        return True
    except:
        return False

# ===== QR CODE ROUTE =====
@app.route("/qr")
def qr_code():
    return send_file("attendance_qr.png", mimetype="image/png")

# ===== CHECK-IN ROUTE =====
@app.route("/checkin")
def checkin():
    token = request.args.get("token")

    if not token or not verify_token(token):
        return "QR Expired or Invalid", 400

    return render_template("form.html", token=token)

# ===== FORM SUBMISSION =====
@app.route("/submit", methods=["POST"])
def submit():
    name = request.form.get("name")
    student_id = request.form.get("student_id")
    email = request.form.get("email")
    token = request.form.get("token")

    if not verify_token(token):
        return "QR Expired. Please rescan.", 400

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Duplicate prevention
    c.execute("SELECT * FROM attendance WHERE student_id=?", (student_id,))
    if c.fetchone():
        conn.close()
        return "You have already checked in.", 400

    timestamp = int(time.time())
    c.execute("""
        INSERT INTO attendance (name, student_id, email, timestamp)
        VALUES (?, ?, ?, ?)
    """, (name, student_id, email, timestamp))

    conn.commit()
    conn.close()

    # Add to CSV file
    append_to_csv(name, student_id, email, timestamp)

    return render_template("success.html", name=name)

# ===== EXPORT ROUTE =====
@app.route("/export")
def export():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT name, student_id, email, timestamp FROM attendance")
    rows = c.fetchall()
    conn.close()

    output = "Name,Student ID,Email,Timestamp\n"
    for row in rows:
        output += ",".join(map(str, row)) + "\n"

    return output, 200, {
        "Content-Type": "text/csv",
        "Content-Disposition": "attachment; filename=attendance.csv"
    }

if __name__ == "__main__":
    app.run(debug=True)