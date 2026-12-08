from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from db import get_db_connection

app = Flask(__name__)
app.secret_key = "secureguard_secret_key"

# Keep the login session available while navigating between pages.
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False  # Local development on http://127.0.0.1
app.config["PERMANENT_SESSION_LIFETIME"] = 60 * 60 * 12  # 12 hours


@app.route("/")
def home():
    return render_template("index.html")



@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form.get("role", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if role not in ("admin", "guard", "client"):
            flash("Please select a valid account type.")
            return render_template("login.html")

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        account = None

        if role == "admin":
            cursor.execute(
                "SELECT * FROM admins WHERE username = %s",
                (username,)
            )
            account = cursor.fetchone()

        elif role == "guard":
            cursor.execute(
                "SELECT * FROM guards WHERE username = %s",
                (username,)
            )
            account = cursor.fetchone()

        elif role == "client":
            cursor.execute(
                "SELECT * FROM clients WHERE username = %s",
                (username,)
            )
            account = cursor.fetchone()

        cursor.close()
        connection.close()

        if account and account["password_hash"] and check_password_hash(
            account["password_hash"], password
        ):
            session.clear()
            session.permanent = True
            session["role"] = role

            if role == "admin":
                session["admin"] = account["username"]
                return redirect(url_for("dashboard"))

            elif role == "guard":
                session["guard_id"] = account["guard_id"]
                session["guard_name"] = account["name"]
                return redirect(url_for("guard_dashboard"))

            elif role == "client":
                session["client_id"] = account["client_id"]
                session["client_name"] = account["company_name"]
                return redirect(url_for("client_dashboard"))

        flash("Invalid username or password!")

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM guards")
    total_guards = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM clients")
    total_clients = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM sites")
    total_sites = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM shifts")
    total_shifts = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM attendance")
    total_attendance = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM incidents")
    total_incidents = cursor.fetchone()["total"]

    cursor.close()
    connection.close()

    return render_template(
        "dashboard.html",
        total_guards=total_guards,
        total_clients=total_clients,
        total_sites=total_sites,
        total_shifts=total_shifts,
        total_attendance=total_attendance,
        total_incidents=total_incidents
    )

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/guard/dashboard")
def guard_dashboard():
    if session.get("role") != "guard":
        return redirect(url_for("login"))

    return render_template(
        "guard_dashboard.html",
        guard_name=session["guard_name"]
    )
@app.route("/client/dashboard")
def client_dashboard():
    if session.get("role") != "client":
        return redirect(url_for("login"))

    return render_template(
        "client_dashboard.html",
        client_name=session["client_name"]
    )
    
@app.route("/guard/attendance", methods=["GET", "POST"])
def guard_attendance():
    if session.get("role") != "guard" or "guard_id" not in session:
        flash("Please log in with your Guard account to access this page.")
        return redirect(url_for("login"))

    guard_id = session["guard_id"]

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        action = request.form["action"]
        site_id = request.form["site_id"]

        # Check whether this site is assigned to this guard today
        cursor.execute("""
            SELECT shift_id FROM shifts
            WHERE guard_id = %s
            AND site_id = %s
            AND shift_date = CURDATE()
        """, (guard_id, site_id))

        assigned_shift = cursor.fetchone()

        if not assigned_shift:
            flash("You are not assigned to this site today!")

        elif action == "check_in":
            cursor.execute("""
                SELECT attendance_id FROM attendance
                WHERE guard_id = %s
                AND site_id = %s
                AND attendance_date = CURDATE()
            """, (guard_id, site_id))

            existing = cursor.fetchone()

            if existing:
                flash("Attendance has already been marked for this site today!")
            else:
                cursor.execute("""
                    INSERT INTO attendance
                    (guard_id, site_id, attendance_date, check_in, status)
                    VALUES (%s, %s, CURDATE(), CURTIME(), 'Present')
                """, (guard_id, site_id))

                connection.commit()
                flash("Check-in successful!")

        elif action == "check_out":
            cursor.execute("""
                UPDATE attendance
                SET check_out = CURTIME()
                WHERE guard_id = %s
                AND site_id = %s
                AND attendance_date = CURDATE()
                AND check_in IS NOT NULL
                AND check_out IS NULL
            """, (guard_id, site_id))

            if cursor.rowcount > 0:
                connection.commit()
                flash("Check-out successful!")
            else:
                flash("No active check-in found for this site!")

    cursor.execute("""
        SELECT DISTINCT sites.site_id, sites.site_name
        FROM shifts
        JOIN sites ON shifts.site_id = sites.site_id
        WHERE shifts.guard_id = %s
        AND shifts.shift_date = CURDATE()
    """, (guard_id,))

    assigned_sites = cursor.fetchall()

    cursor.execute("""
        SELECT attendance.*, sites.site_name
        FROM attendance
        JOIN sites ON attendance.site_id = sites.site_id
        WHERE attendance.guard_id = %s
        ORDER BY attendance.attendance_date DESC
    """, (guard_id,))

    records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "guard_attendance.html",
        assigned_sites=assigned_sites,
        records=records
    )

@app.route("/guard/shifts")
def guard_shifts():
    if session.get("role") != "guard" or "guard_id" not in session:
        flash("Please log in with your Guard account to access this page.")
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT shifts.*, sites.site_name, sites.location
        FROM shifts
        JOIN sites ON shifts.site_id = sites.site_id
        WHERE shifts.guard_id = %s
        ORDER BY shifts.shift_date DESC
    """, (session["guard_id"],))

    shifts = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("guard_shifts.html", shifts=shifts)


@app.route("/guards", methods=["GET", "POST"])
def guards():
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        name = request.form["name"]
        phone = request.form["phone"]
        email = request.form["email"]
        address = request.form["address"]
        gender = request.form["gender"]
        joining_date = request.form["joining_date"]
        salary = request.form["salary"]

        cursor.execute("""
            INSERT INTO guards
            (name, phone, email, address, gender, joining_date, salary)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (name, phone, email, address, gender, joining_date, salary))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for("guards"))

    cursor.execute("SELECT * FROM guards ORDER BY guard_id DESC")
    all_guards = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("guards.html", guards=all_guards)


@app.route("/delete_guard/<int:guard_id>", methods=["POST"])
def delete_guard(guard_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM guards WHERE guard_id = %s",
        (guard_id,)
    )

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for("guards"))
@app.route("/edit_guard/<int:guard_id>", methods=["GET", "POST"])
def edit_guard(guard_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        cursor.execute("""
            UPDATE guards
            SET name=%s, phone=%s, email=%s, gender=%s,
                joining_date=%s, salary=%s, address=%s
            WHERE guard_id=%s
        """, (
            request.form["name"],
            request.form["phone"],
            request.form["email"],
            request.form["gender"],
            request.form["joining_date"],
            request.form["salary"],
            request.form["address"],
            guard_id
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("guards"))

    cursor.execute(
        "SELECT * FROM guards WHERE guard_id = %s",
        (guard_id,)
    )
    guard = cursor.fetchone()

    cursor.close()
    connection.close()

    return render_template("edit_guard.html", guard=guard)
@app.route("/clients", methods=["GET", "POST"])
def clients():
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        company_name = request.form["company_name"]
        contact_person = request.form["contact_person"]
        phone = request.form["phone"]
        email = request.form["email"]
        address = request.form["address"]

        cursor.execute("""
            INSERT INTO clients
            (company_name, contact_person, phone, email, address)
            VALUES (%s, %s, %s, %s, %s)
        """, (company_name, contact_person, phone, email, address))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("clients"))

    cursor.execute("SELECT * FROM clients ORDER BY client_id DESC")
    all_clients = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("clients.html", clients=all_clients)
@app.route("/delete_client/<int:client_id>", methods=["POST"])
def delete_client(client_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM clients WHERE client_id = %s",
        (client_id,)
    )

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for("clients"))
@app.route("/edit_client/<int:client_id>", methods=["GET", "POST"])
def edit_client(client_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        cursor.execute("""
            UPDATE clients
            SET company_name=%s, contact_person=%s,
                phone=%s, email=%s, address=%s
            WHERE client_id=%s
        """, (
            request.form["company_name"],
            request.form["contact_person"],
            request.form["phone"],
            request.form["email"],
            request.form["address"],
            client_id
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("clients"))

    cursor.execute(
        "SELECT * FROM clients WHERE client_id=%s",
        (client_id,)
    )
    client = cursor.fetchone()

    cursor.close()
    connection.close()

    return render_template("edit_client.html", client=client)

@app.route("/sites", methods=["GET", "POST"])
def sites():
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        site_name = request.form["site_name"]
        location = request.form["location"]
        client_id = request.form["client_id"]

        cursor.execute("""
            INSERT INTO sites (site_name, location, client_id)
            VALUES (%s, %s, %s)
        """, (site_name, location, client_id))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("sites"))

    cursor.execute("""
        SELECT sites.*, clients.company_name
        FROM sites
        LEFT JOIN clients ON sites.client_id = clients.client_id
        ORDER BY sites.site_id DESC
    """)
    all_sites = cursor.fetchall()

    cursor.execute("SELECT * FROM clients ORDER BY company_name")
    all_clients = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "sites.html",
        sites=all_sites,
        clients=all_clients
    )
@app.route("/delete_site/<int:site_id>", methods=["POST"])
def delete_site(site_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM sites WHERE site_id = %s",
        (site_id,)
    )

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for("sites"))
@app.route("/edit_site/<int:site_id>", methods=["GET", "POST"])
def edit_site(site_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        cursor.execute("""
            UPDATE sites
            SET site_name=%s, location=%s, client_id=%s
            WHERE site_id=%s
        """, (
            request.form["site_name"],
            request.form["location"],
            request.form["client_id"],
            site_id
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("sites"))

    cursor.execute(
        "SELECT * FROM sites WHERE site_id=%s",
        (site_id,)
    )
    site = cursor.fetchone()

    cursor.execute("SELECT * FROM clients ORDER BY company_name")
    clients = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("edit_site.html", site=site, clients=clients)


@app.route("/shifts", methods=["GET", "POST"])
def shifts():
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        guard_id = request.form["guard_id"]
        site_id = request.form["site_id"]
        shift_date = request.form["shift_date"]
        start_time = request.form["start_time"]
        end_time = request.form["end_time"]

        cursor.execute("""
            INSERT INTO shifts
            (guard_id, site_id, shift_date, start_time, end_time)
            VALUES (%s, %s, %s, %s, %s)
        """, (guard_id, site_id, shift_date, start_time, end_time))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("shifts"))

    cursor.execute("""
        SELECT shifts.*, guards.name, sites.site_name
        FROM shifts
        JOIN guards ON shifts.guard_id = guards.guard_id
        JOIN sites ON shifts.site_id = sites.site_id
        ORDER BY shifts.shift_date DESC
    """)
    all_shifts = cursor.fetchall()

    cursor.execute("SELECT * FROM guards ORDER BY name")
    all_guards = cursor.fetchall()

    cursor.execute("SELECT * FROM sites ORDER BY site_name")
    all_sites = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "shifts.html",
        shifts=all_shifts,
        guards=all_guards,
        sites=all_sites
    )
@app.route("/delete_shift/<int:shift_id>", methods=["POST"])
def delete_shift(shift_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM shifts WHERE shift_id = %s",
        (shift_id,)
    )

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for("shifts"))
@app.route("/edit_shift/<int:shift_id>", methods=["GET", "POST"])
def edit_shift(shift_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        guard_id = request.form["guard_id"]
        site_id = request.form["site_id"]
        shift_date = request.form["shift_date"]
        start_time = request.form["start_time"]
        end_time = request.form["end_time"]

        cursor.execute("""
            UPDATE shifts
            SET guard_id=%s, site_id=%s, shift_date=%s,
                start_time=%s, end_time=%s
            WHERE shift_id=%s
        """, (guard_id, site_id, shift_date,
              start_time, end_time, shift_id))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("shifts"))

    cursor.execute(
        "SELECT * FROM shifts WHERE shift_id = %s",
        (shift_id,)
    )
    shift = cursor.fetchone()

    cursor.execute("SELECT * FROM guards ORDER BY name")
    guards = cursor.fetchall()

    cursor.execute("SELECT * FROM sites ORDER BY site_name")
    sites = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "edit_shift.html",
        shift=shift,
        guards=guards,
        sites=sites
    )

@app.route("/attendance")
def attendance():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT attendance.*, guards.name, sites.site_name
        FROM attendance
        JOIN guards ON attendance.guard_id = guards.guard_id
        JOIN sites ON attendance.site_id = sites.site_id
        ORDER BY attendance.attendance_date DESC
    """)

    records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "attendance.html",
        records=records
    )


@app.route("/incidents", methods=["GET", "POST"])
def incidents():
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        guard_id = request.form["guard_id"]
        site_id = request.form["site_id"]
        incident_date = request.form["incident_date"]
        description = request.form["description"]
        severity = request.form["severity"]

        cursor.execute("""
            INSERT INTO incidents
            (guard_id, site_id, incident_date, description, severity)
            VALUES (%s, %s, %s, %s, %s)
        """, (guard_id, site_id, incident_date, description, severity))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("incidents"))

    cursor.execute("""
        SELECT incidents.*, guards.name, sites.site_name
        FROM incidents
        LEFT JOIN guards ON incidents.guard_id = guards.guard_id
        LEFT JOIN sites ON incidents.site_id = sites.site_id
        ORDER BY incidents.incident_date DESC
    """)
    all_incidents = cursor.fetchall()

    cursor.execute("SELECT * FROM guards ORDER BY name")
    guards = cursor.fetchall()

    cursor.execute("SELECT * FROM sites ORDER BY site_name")
    sites = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "incidents.html",
        incidents=all_incidents,
        guards=guards,
        sites=sites
    )
@app.route("/delete_incident/<int:incident_id>", methods=["POST"])
def delete_incident(incident_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM incidents WHERE incident_id = %s",
        (incident_id,)
    )

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for("incidents"))
@app.route("/edit_incident/<int:incident_id>", methods=["GET", "POST"])
def edit_incident(incident_id):
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        guard_id = request.form["guard_id"] or None
        site_id = request.form["site_id"] or None
        incident_date = request.form["incident_date"]
        description = request.form["description"]
        severity = request.form["severity"]
        status = request.form["status"]

        cursor.execute("""
            UPDATE incidents
            SET guard_id=%s, site_id=%s, incident_date=%s,
                description=%s, severity=%s, status=%s
            WHERE incident_id=%s
        """, (guard_id, site_id, incident_date,
              description, severity, status, incident_id))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("incidents"))

    cursor.execute(
        "SELECT * FROM incidents WHERE incident_id = %s",
        (incident_id,)
    )
    incident = cursor.fetchone()

    cursor.execute("SELECT * FROM guards ORDER BY name")
    guards = cursor.fetchall()

    cursor.execute("SELECT * FROM sites ORDER BY site_name")
    sites = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "edit_incident.html",
        incident=incident,
        guards=guards,
        sites=sites
    )
@app.route("/reports")
def reports():
    if "admin" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM guards")
    total_guards = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM clients")
    total_clients = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM sites")
    total_sites = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM shifts")
    total_shifts = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM attendance")
    total_attendance = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM incidents")
    total_incidents = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT severity, COUNT(*) AS total
        FROM incidents
        GROUP BY severity
    """)
    severity_data = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "reports.html",
        total_guards=total_guards,
        total_clients=total_clients,
        total_sites=total_sites,
        total_shifts=total_shifts,
        total_attendance=total_attendance,
        total_incidents=total_incidents,
        severity_data=severity_data
    )

@app.route("/guard/incidents", methods=["GET", "POST"])
def guard_incidents():
    if session.get("role") != "guard" or "guard_id" not in session:
        flash("Please log in with your Guard account to access this page.")
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    guard_id = session["guard_id"]

    if request.method == "POST":
        site_id = request.form["site_id"]
        incident_date = request.form["incident_date"]
        description = request.form["description"]
        severity = request.form["severity"]

        cursor.execute("""
            SELECT shift_id FROM shifts
            WHERE guard_id = %s
            AND site_id = %s
        """, (guard_id, site_id))

        assigned = cursor.fetchone()

        if assigned:
            cursor.execute("""
                INSERT INTO incidents
                (guard_id, site_id, incident_date, description, severity)
                VALUES (%s, %s, %s, %s, %s)
            """, (guard_id, site_id, incident_date, description, severity))

            connection.commit()
            flash("Incident reported successfully!")
        else:
            flash("You can report incidents only at your assigned sites.")

    cursor.execute("""
        SELECT DISTINCT sites.site_id, sites.site_name
        FROM shifts
        JOIN sites ON shifts.site_id = sites.site_id
        WHERE shifts.guard_id = %s
    """, (guard_id,))

    assigned_sites = cursor.fetchall()

    cursor.execute("""
        SELECT incidents.*, sites.site_name
        FROM incidents
        JOIN sites ON incidents.site_id = sites.site_id
        WHERE incidents.guard_id = %s
        ORDER BY incidents.incident_date DESC
    """, (guard_id,))

    records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "guard_incidents.html",
        assigned_sites=assigned_sites,
        records=records
    )
    
@app.route("/client/sites")
def client_sites():
    if session.get("role") != "client":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT site_id, site_name, location
        FROM sites
        WHERE client_id = %s
        ORDER BY site_name
    """, (session["client_id"],))

    sites = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("client_sites.html", sites=sites)


@app.route("/client/guards")
def client_guards():
    if session.get("role") != "client":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT DISTINCT
            guards.guard_id,
            guards.name,
            guards.phone,
            guards.email,
            sites.site_name
        FROM shifts
        JOIN guards ON shifts.guard_id = guards.guard_id
        JOIN sites ON shifts.site_id = sites.site_id
        WHERE sites.client_id = %s
        ORDER BY guards.name
    """, (session["client_id"],))

    guards = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("client_guards.html", guards=guards)


@app.route("/client/attendance")
def client_attendance():
    if session.get("role") != "client":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT attendance.*, guards.name, sites.site_name
        FROM attendance
        JOIN guards ON attendance.guard_id = guards.guard_id
        JOIN sites ON attendance.site_id = sites.site_id
        WHERE sites.client_id = %s
        ORDER BY attendance.attendance_date DESC
    """, (session["client_id"],))

    records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("client_attendance.html", records=records)

@app.route("/client/incidents")
def client_incidents():
    if session.get("role") != "client":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT incidents.*, guards.name, sites.site_name
        FROM incidents
        JOIN sites ON incidents.site_id = sites.site_id
        LEFT JOIN guards ON incidents.guard_id = guards.guard_id
        WHERE sites.client_id = %s
        ORDER BY incidents.incident_date DESC
    """, (session["client_id"],))

    records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("client_incidents.html", records=records)

if __name__ == "__main__":
    app.run(debug=True)


