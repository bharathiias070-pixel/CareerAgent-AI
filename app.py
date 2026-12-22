
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify, flash
)
import sqlite3
import os

from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from pypdf import PdfReader


app = Flask(__name__)
app.secret_key = "careeragent_ai_secret_key"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_DIR = os.path.join(BASE_DIR, "database")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

os.makedirs(DATABASE_DIR, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DB_PATH = os.path.join(DATABASE_DIR, "careeragent.db")

ALLOWED_EXTENSIONS = {"pdf"}

TOPICS = [
    "Programming Fundamentals",
    "HTML and CSS",
    "JavaScript",
    "Backend Development",
    "Database and SQL",
    "Project Development"
]


# DATABASE CREATION

def create_database():
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            completed INTEGER DEFAULT 0,
            UNIQUE(user_id, topic)
        )
    """)

    conn.commit()
    conn.close()


# HOME PAGE

@app.route("/")
def home():
    return render_template("index.html")


# REGISTRATION

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]

        if not name or not email or not password:
            flash("Please fill all fields.", "error")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        conn = sqlite3.connect(DB_PATH)

        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )

            conn.commit()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Email already registered!", "error")
            return redirect(url_for("register"))

        finally:
            conn.close()

    return render_template("register.html")


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip()
        password = request.form["password"]

        conn = sqlite3.connect(DB_PATH)

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user[3], password):

            session["user_id"] = user[0]
            session["user_name"] = user[1]

            flash("Login successful!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password!", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


# DASHBOARD

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)

    completed_topics = conn.execute("""
        SELECT COUNT(*)
        FROM user_progress
        WHERE user_id = ? AND completed = 1
    """, (session["user_id"],)).fetchone()[0]

    conn.close()

    total_topics = len(TOPICS)
    progress_percentage = int(
        (completed_topics / total_topics) * 100
    )

    return render_template(
        "dashboard.html",
        name=session["user_name"],
        total_topics=total_topics,
        completed_topics=completed_topics,
        progress_percentage=progress_percentage
    )


# CAREER GUIDANCE

@app.route("/career-guidance", methods=["GET", "POST"])
def career_guidance():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        education = request.form.get("education", "")
        domain = request.form.get("domain", "")
        skills = request.form.get("skills", "")

        recommendations = {
            "Artificial Intelligence": [
                "AI Engineer",
                "Machine Learning Engineer",
                "AI Developer"
            ],
            "Machine Learning": [
                "Machine Learning Engineer",
                "Data Scientist",
                "AI Engineer"
            ],
            "Web Development": [
                "Python Full Stack Developer",
                "Java Full Stack Developer",
                "Web Developer"
            ],
            "Data Science": [
                "Data Analyst",
                "Data Scientist",
                "Business Intelligence Analyst"
            ],
            "Cybersecurity": [
                "Security Analyst",
                "Cybersecurity Engineer",
                "Network Security Engineer"
            ],
            "Cloud Computing": [
                "Cloud Engineer",
                "DevOps Engineer",
                "Cloud Administrator"
            ]
        }

        suggested_roles = recommendations.get(
            domain,
            ["Software Developer", "IT Analyst", "Technical Engineer"]
        )

        return render_template(
            "career_result.html",
            education=education,
            domain=domain,
            skills=skills,
            recommendations=suggested_roles
        )

    return render_template("career_guidance.html")


# SKILL GAP ANALYSIS

@app.route("/skill-gap", methods=["GET", "POST"])
def skill_gap():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        domain = request.form.get("domain", "")
        skills = request.form.get("skills", "")

        required_skills = {
            "Artificial Intelligence": [
                "Python", "Machine Learning", "Deep Learning",
                "Data Analysis", "SQL"
            ],
            "Web Development": [
                "HTML", "CSS", "JavaScript", "Python", "SQL"
            ],
            "Data Science": [
                "Python", "SQL", "Statistics", "Data Visualization"
            ],
            "Cybersecurity": [
                "Networking", "Linux", "Python", "Security Fundamentals"
            ],
            "Cloud Computing": [
                "Linux", "Networking", "Cloud Platforms", "DevOps"
            ]
        }

        required = required_skills.get(
            domain,
            ["Programming", "Problem Solving", "Database"]
        )

        user_skills = [
            skill.strip().lower()
            for skill in skills.split(",")
        ]

        missing_skills = [
            skill for skill in required
            if skill.lower() not in user_skills
        ]

        return render_template(
            "skill_result.html",
            domain=domain,
            skills=skills,
            missing_skills=missing_skills
        )

    return render_template("skill_gap.html")


# RESUME ANALYZER

@app.route("/resume-analyzer", methods=["GET", "POST"])
def resume_analyzer():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        if "resume" not in request.files:
            flash("Please select a resume PDF.", "error")
            return redirect(url_for("resume_analyzer"))

        file = request.files["resume"]

        if file.filename == "":
            flash("Please select a file.", "error")
            return redirect(url_for("resume_analyzer"))

        if not file.filename.lower().endswith(".pdf"):
            flash("Only PDF files are allowed.", "error")
            return redirect(url_for("resume_analyzer"))

        filename = secure_filename(file.filename)
        filepath = os.path.join(UPLOAD_FOLDER, filename)

        try:
            file.save(filepath)

            reader = PdfReader(filepath)

            resume_text = ""

            for page in reader.pages:
                resume_text += page.extract_text() or ""

            return render_template(
                "resume_result.html",
                filename=filename,
                resume_text=resume_text
            )

        except Exception:
            flash("Unable to read this PDF. Please try another file.", "error")
            return redirect(url_for("resume_analyzer"))

    return render_template("resume.html")


# INTERVIEW PREPARATION

@app.route("/interview")
def interview():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("interview.html")


@app.route("/technical-interview")
def technical_interview():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("technical_interview.html")


@app.route("/hr-interview")
def hr_interview():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("hr_interview.html")


@app.route("/aptitude")
def aptitude():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("aptitude.html")


# LEARNING ROADMAP

@app.route("/roadmap")
def roadmap():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("roadmap.html")


# PROGRESS TRACKING

@app.route("/progress")
def progress():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("progress.html")


# SAVE PROGRESS

@app.route("/save-progress", methods=["POST"])
def save_progress():

    if "user_id" not in session:
        return jsonify({"success": False, "message": "Please login"}), 401

    data = request.get_json(silent=True) or {}

    topic = data.get("topic")
    completed = data.get("completed")

    if topic not in TOPICS:
        return jsonify({"success": False, "message": "Invalid topic"}), 400

    if completed not in [True, False]:
        return jsonify({"success": False, "message": "Invalid progress value"}), 400

    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        INSERT INTO user_progress (user_id, topic, completed)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id, topic)
        DO UPDATE SET completed = excluded.completed
    """, (
        session["user_id"],
        topic,
        int(completed)
    ))

    conn.commit()
    conn.close()

    return jsonify({"success": True})


# GET PROGRESS

@app.route("/get-progress")
def get_progress():

    if "user_id" not in session:
        return jsonify({"completed_topics": []}), 401

    conn = sqlite3.connect(DB_PATH)

    rows = conn.execute("""
        SELECT topic
        FROM user_progress
        WHERE user_id = ? AND completed = 1
    """, (session["user_id"],)).fetchall()

    conn.close()

    completed_topics = [row[0] for row in rows]

    return jsonify({"completed_topics": completed_topics})


# LOGOUT

@app.route("/logout")
def logout():

    session.clear()
    flash("You have logged out successfully.", "success")

    return redirect(url_for("login"))


# RUN APPLICATION

if __name__ == "__main__":

    create_database()

    app.run(debug=True)
