from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
import os
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import webbrowser
from threading import Timer

ALLOWED_EXTENSIONS = {"png","jpg","jpeg","pdf"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".",1)[1].lower() in ALLOWED_EXTENSIONS

app = Flask(__name__)
app.secret_key = "civicvoice_secret"

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Automatically create uploads folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ===========================
# DATABASE CONNECTION
# ===========================

def get_db():
    conn = sqlite3.connect("civicvoice.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        mobile TEXT,
        dob TEXT,
        email TEXT UNIQUE,
        password TEXT,
        address TEXT,
        pincode TEXT,
        photo TEXT,
        id_proof TEXT
        )
        """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS complaints(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        category TEXT,
        description TEXT,
        image TEXT,
        location TEXT,
        landmark TEXT,
        status TEXT DEFAULT 'Pending',
        created_at TEXT,
        real_count INTEGER DEFAULT 0,
        fake_count INTEGER DEFAULT 0
        )
        """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS votes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        complaint_id INTEGER,
        vote_type TEXT
    )
    """)

    db.commit()


init_db()


# ===========================
# HOME
# ===========================

@app.route("/")
def home():
    return redirect("/register")


# ===========================
# USER REGISTRATION
# ===========================

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        db = get_db()

        # Check if email already exists
        email = request.form["email"].lower()
        existing_user = db.execute(
            "SELECT * FROM users WHERE email=?",
            (email,)
        ).fetchone()

        if existing_user:
            flash("Email already registered!")
            return redirect("/register")

        # PROFILE PHOTO
        photo = request.files.get("photo")
        filename = None

        if photo and photo.filename:
            filename = secure_filename(photo.filename)
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))


        # ID PROOF
        id_proof = request.files.get("id_proof")
        id_filename = None

        if id_proof and allowed_file(id_proof.filename):
            id_filename = secure_filename(id_proof.filename)
            id_proof.save(os.path.join(app.config["UPLOAD_FOLDER"], id_filename))
        else:
            flash("Invalid ID proof file. Upload JPG, PNG or PDF.")
            return redirect("/register")

        hashed_password = generate_password_hash(request.form["password"])

        db.execute("""
        INSERT INTO users(name, mobile, dob, email, password, address, pincode, photo, id_proof)
        VALUES(?,?,?,?,?,?,?,?,?)
        """, (
            (
            request.form["name"],
            request.form["mobile"],
            request.form["dob"],
            email,
            hashed_password,
            request.form["address"],
            request.form["pincode"],
            filename,
            id_filename
            )
        ))

        db.commit()
        flash("Registration successful! Please login.")
        return redirect("/login")

    return render_template("register.html")


# ===========================
# USER LOGIN
# ===========================

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        db = get_db()
        email = request.form["email"].lower()
        user = db.execute(
            "SELECT * FROM users WHERE email=?",
            (email,)
        ).fetchone()

        if user and check_password_hash(user["password"], request.form["password"]):
            session.clear()
            session["user_id"]    = user["id"]
            session["user_name"]  = user["name"]
            session["user_photo"] = user["photo"]
            return redirect("/dashboard")

        flash("Invalid email or password.")

    return render_template("login.html")


# ===========================
# ADMIN LOGIN
# ===========================

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form["password"] == "admin123":
            session.clear()
            session["admin"] = True
            return redirect("/dashboard")

        flash("Invalid admin password.")

    return render_template("admin_login.html")


# ===========================
# DASHBOARD
# ===========================

@app.route("/dashboard")
def dashboard():
    db = get_db()

    # -------- ADMIN VIEW --------
    if "admin" in session:
        complaints = db.execute("""
            SELECT complaints.*, users.name, users.photo
            FROM complaints
            JOIN users ON complaints.user_id = users.id
            ORDER BY complaints.id DESC
        """).fetchall()

        return render_template(
            "dashboard.html",
            complaints=complaints,
            admin=True
        )

    # -------- CITIZEN VIEW --------
    if "user_id" in session:

        # This user's own complaints
        my_complaints = db.execute("""
            SELECT * FROM complaints
            WHERE user_id = ?
            ORDER BY id DESC
        """, (session["user_id"],)).fetchall()

        # All public complaints (with citizen name)
        all_complaints = db.execute("""
            SELECT complaints.*, users.name
            FROM complaints
            JOIN users ON complaints.user_id = users.id
            ORDER BY complaints.id DESC
        """).fetchall()

        return render_template(
            "dashboard.html",
            complaints=my_complaints,
            all_complaints=all_complaints
        )

    return redirect("/login")


# ===========================
# COMPLAINT FORM PAGE
# ===========================

@app.route("/complaint")
def complaint():
    if "user_id" not in session:
        return redirect("/login")

    return render_template(
        "complaint.html",
        mode=request.args.get("mode"),
        category=request.args.get("category")
    )


# ===========================
# SUBMIT COMPLAINT
# ===========================

@app.route("/add_complaint", methods=["POST"])
def add_complaint():
    if "user_id" not in session:
        return redirect("/login")

    image = request.files.get("image")
    filename = None

    if image and allowed_file(image.filename):
        filename = secure_filename(image.filename)
        image.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
    elif image and image.filename:
        flash("Invalid image file. Upload JPG, PNG or PDF.")
        return redirect("/complaint")

    db = get_db()
    db.execute("""
        INSERT INTO complaints(user_id, category, description, image, location, landmark, created_at)
        VALUES(?, ?, ?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        request.form["category"],
        request.form["description"],
        filename,
        request.form["location"],
        request.form.get("landmark", ""),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    db.commit()
    flash("Complaint submitted successfully!")
    return redirect("/dashboard")


# ===========================
# UPDATE COMPLAINT STATUS (ADMIN)
# ===========================

@app.route("/update_status", methods=["POST"])
def update_status():
    if "admin" not in session:
        return redirect("/login")

    db = get_db()
    db.execute("""
        UPDATE complaints SET status = ?
        WHERE id = ?
    """, (
        request.form["status"],
        request.form["complaint_id"]
    ))

    db.commit()
    flash("Status updated.")
    return redirect("/dashboard")


# ===========================
# DELETE COMPLAINT (ADMIN)
# ===========================

@app.route("/delete_complaint", methods=["POST"])
def delete_complaint():
    if "admin" not in session:
        return redirect("/login")

    db = get_db()
    db.execute(
        "DELETE FROM complaints WHERE id = ?",
        (request.form["complaint_id"],)
    )

    db.commit()
    flash("Complaint deleted.")
    return redirect("/dashboard")

# ===========================
# real and fake complaint
# ===========================


@app.route("/vote_real/<int:complaint_id>")
def vote_real(complaint_id):

    if "user_id" not in session:
        return redirect("/login")

    db = get_db()
    user_id = session["user_id"]

    existing = db.execute(
        "SELECT * FROM votes WHERE user_id=? AND complaint_id=?",
        (user_id, complaint_id)
    ).fetchone()

    if existing:
        flash("You already voted for this complaint")
        return redirect("/dashboard")

    db.execute(
        "INSERT INTO votes(user_id, complaint_id, vote_type) VALUES(?,?,?)",
        (user_id, complaint_id, "real")
    )

    db.execute(
        "UPDATE complaints SET real_count = real_count + 1 WHERE id=?",
        (complaint_id,)
    )

    db.commit()

    return redirect("/dashboard")


@app.route("/vote_fake/<int:complaint_id>")
def vote_fake(complaint_id):

    if "user_id" not in session:
        return redirect("/login")

    db = get_db()
    user_id = session["user_id"]

    existing = db.execute(
        "SELECT * FROM votes WHERE user_id=? AND complaint_id=?",
        (user_id, complaint_id)
    ).fetchone()

    if existing:
        flash("You already voted for this complaint")
        return redirect("/dashboard")

    db.execute(
        "INSERT INTO votes(user_id, complaint_id, vote_type) VALUES(?,?,?)",
        (user_id, complaint_id, "fake")
    )

    db.execute(
        "UPDATE complaints SET fake_count = fake_count + 1 WHERE id=?",
        (complaint_id,)
    )

    db.commit()

    return redirect("/dashboard")



# ===========================
# LOGOUT
# ===========================

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ===========================
# RUN SERVER
# ===========================

if __name__ == "__main__":
    print("Serving on http://127.0.0.1:5000")
    
    # Open the browser automatically exactly once
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:5000")).start()

    app.run(host="127.0.0.1", port=5000, debug=True)
