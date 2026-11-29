import os
from datetime import datetime, timedelta
from functools import wraps

import mysql.connector
from flask import Flask, jsonify, render_template, request, session

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "airport"),
    )

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return jsonify({"error": "Please log in as administrator."}), 401
        return fn(*args, **kwargs)
    return wrapper

def update_statuses(cursor):
    """Apply the status timing rules described in the project report."""
    now = datetime.now()
    cursor.execute("SELECT flight_id, departure_time, arrival_time, status FROM flights")
    for fid, dep, arr, old_status in cursor.fetchall():
        if not dep or not arr:
            continue
        if now < dep - timedelta(minutes=30):
            new_status = "Scheduled"
        elif dep - timedelta(minutes=30) <= now <= dep:
            new_status = "Departing Soon"
        elif dep < now < arr:
            new_status = "In Air"
        else:
            new_status = "Arrived"
        if new_status != old_status:
            cursor.execute(
                "UPDATE flights SET status=%s, last_status_update=NOW() WHERE flight_id=%s",
                (new_status, fid),
            )

    cursor.execute("""
        SELECT p.passenger_id, f.departure_time, p.status
        FROM passengers p JOIN flights f ON p.flight_id=f.flight_id
    """)
    for pid, dep, old_status in cursor.fetchall():
        if not dep:
            continue
        seconds = (dep - now).total_seconds()
        if seconds > 7200:
            new_status = "Not Checked-in"
        elif seconds > 0:
            new_status = "Checked-in"
        else:
            new_status = "Boarded"
        if new_status != old_status:
            cursor.execute(
                "UPDATE passengers SET status=%s, last_status_update=NOW() WHERE passenger_id=%s",
                (new_status, pid),
            )

def rows_as_dict(cursor):
    names = [col[0] for col in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/flights")
def flights():
    conn = get_db()
    try:
        cur = conn.cursor()
        update_statuses(cur)
        conn.commit()
        search = request.args.get("q", "").strip()
        sql = """SELECT flight_id, flight_number, airline, source, destination,
                 departure_time, arrival_time, status, last_status_update
                 FROM flights"""
        params = []
        if search:
            like = f"%{search}%"
            sql += """ WHERE flight_number LIKE %s OR airline LIKE %s
                       OR source LIKE %s OR destination LIKE %s OR status LIKE %s"""
            params = [like] * 5
        sql += " ORDER BY departure_time"
        cur.execute(sql, params)
        data = rows_as_dict(cur)
        for item in data:
            for key in ("departure_time", "arrival_time", "last_status_update"):
                item[key] = item[key].strftime("%Y-%m-%d %H:%M:%S") if item[key] else None
        return jsonify(data)
    finally:
        conn.close()

@app.post("/api/login")
def login():
    data = request.get_json() or {}
    if data.get("username") == ADMIN_USERNAME and data.get("password") == ADMIN_PASSWORD:
        session["admin"] = True
        return jsonify({"message": "Login successful."})
    return jsonify({"error": "Invalid username or password."}), 401

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out."})

@app.get("/api/session")
def session_status():
    return jsonify({"admin": bool(session.get("admin"))})

@app.route("/api/flights", methods=["POST"])
@admin_required
def add_flight():
    d = request.get_json() or {}
    required = ["flight_number", "airline", "source", "destination", "departure_time", "arrival_time"]
    if any(not str(d.get(k, "")).strip() for k in required):
        return jsonify({"error": "Please complete all flight fields."}), 400
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""INSERT INTO flights
            (flight_number, airline, source, destination, departure_time, arrival_time)
            VALUES (%s,%s,%s,%s,%s,%s)""",
            tuple(d[k] for k in required))
        conn.commit()
        return jsonify({"message": "Flight added successfully.", "id": cur.lastrowid}), 201
    except mysql.connector.IntegrityError:
        return jsonify({"error": "That flight number already exists."}), 409
    finally:
        conn.close()

@app.put("/api/flights/<int:fid>")
@admin_required
def edit_flight(fid):
    d = request.get_json() or {}
    fields = ["flight_number", "airline", "source", "destination", "departure_time", "arrival_time"]
    updates = [(k, d[k]) for k in fields if k in d]
    if not updates:
        return jsonify({"error": "No changes were provided."}), 400
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE flights SET " + ", ".join(f"{k}=%s" for k, _ in updates) +
                    ", last_status_update=NOW() WHERE flight_id=%s",
                    [v for _, v in updates] + [fid])
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Flight not found."}), 404
        return jsonify({"message": "Flight updated successfully."})
    finally:
        conn.close()

@app.delete("/api/flights/<int:fid>")
@admin_required
def remove_flight(fid):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM flights WHERE flight_id=%s", (fid,))
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Flight not found."}), 404
        return jsonify({"message": "Flight deleted. Related passenger records are also removed."})
    finally:
        conn.close()

@app.get("/api/passengers")
@admin_required
def passengers():
    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        update_statuses(cur)
        conn.commit()
        cur.execute("""SELECT p.passenger_id, p.name, p.flight_id, f.flight_number,
            p.email, p.phone, p.seat_number, p.status, p.last_status_update
            FROM passengers p JOIN flights f ON p.flight_id=f.flight_id
            ORDER BY p.passenger_id""")
        data = cur.fetchall()
        for item in data:
            item["last_status_update"] = item["last_status_update"].strftime("%Y-%m-%d %H:%M:%S") if item["last_status_update"] else None
        return jsonify(data)
    finally:
        conn.close()

@app.post("/api/passengers")
@admin_required
def add_passenger():
    d = request.get_json() or {}
    if not d.get("flight_id") or not str(d.get("name", "")).strip():
        return jsonify({"error": "Flight ID and passenger name are required."}), 400
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""INSERT INTO passengers (flight_id,name,email,phone,seat_number)
                       VALUES (%s,%s,%s,%s,%s)""",
                    (d["flight_id"], d["name"], d.get("email"), d.get("phone"), d.get("seat_number")))
        conn.commit()
        return jsonify({"message": "Passenger added successfully.", "id": cur.lastrowid}), 201
    except mysql.connector.IntegrityError:
        return jsonify({"error": "The selected flight does not exist."}), 400
    finally:
        conn.close()

@app.put("/api/passengers/<int:pid>")
@admin_required
def edit_passenger(pid):
    d = request.get_json() or {}
    fields = ["name", "email", "phone", "seat_number", "flight_id"]
    updates = [(k, d[k]) for k in fields if k in d]
    if not updates:
        return jsonify({"error": "No changes were provided."}), 400
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE passengers SET " + ", ".join(f"{k}=%s" for k, _ in updates) +
                    ", last_status_update=NOW() WHERE passenger_id=%s",
                    [v for _, v in updates] + [pid])
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Passenger not found or no values changed."}), 404
        return jsonify({"message": "Passenger updated successfully."})
    finally:
        conn.close()

@app.delete("/api/passengers/<int:pid>")
@admin_required
def remove_passenger(pid):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM passengers WHERE passenger_id=%s", (pid,))
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Passenger not found."}), 404
        return jsonify({"message": "Passenger deleted successfully."})
    finally:
        conn.close()

if __name__ == "__main__":
    app.run(debug=True)
