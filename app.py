from flask import Flask, render_template, request, session, redirect, url_for, send_file
import sqlite3
import cohere
import re
import hashlib
from datetime import date
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

# ======================================================
# 🎓 Flask Setup
# ======================================================
app = Flask(__name__)
app.secret_key = "supersecretkey"

# ======================================================
# 🤖 Cohere AI Setup
# ======================================================
co = cohere.Client("TRUPOrmg3xf5maDo8gJjqwESOEpCNuUXO095YhRQ")

# ======================================================
# 🗃️ Database Setup
# ======================================================
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # Students table
    c.execute('''CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    regno TEXT UNIQUE,
                    course TEXT,
                    department TEXT,
                    password TEXT,
                    dob TEXT
                )''')

    # Chats table
    c.execute('''CREATE TABLE IF NOT EXISTS chats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    regno TEXT,
                    sender TEXT,
                    message TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )''')

    conn.commit()
    conn.close()

init_db()

# ======================================================
# 📚 Predefined Answers
# ======================================================
predefined_answers = {
    "courses": "SCSVMV University, Kanchipuram offers UG, PG, and research programs in Arts, Science, Commerce, Engineering, and Management.",
    "admission": "Admissions are based on merit, entrance exams, and counseling. Visit https://www.kanchiuniv.ac.in for details.",
    "fees": "The fee structure varies by course. UG: ₹40,000–₹60,000/year, PG: ₹50,000–₹80,000/year.",
    "location": "SCSVMV University is located at Enathur, near Kanchipuram, Tamil Nadu – 5 km from Kanchipuram Bus Stand.",
    "about": "Sri Chandrasekharendra Saraswathi Viswa Mahavidyalaya (SCSVMV) is a Deemed University founded in 1993 by the Sri Kanchi Kamakoti Peetam Charitable Trust."
}

# ======================================================
# 🏠 Home
# ======================================================
@app.route("/")
def home():
    return render_template("home.html")

# ======================================================
# 👨‍🎓 Student Login
# ======================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        regno = request.form["regno"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT * FROM students WHERE regno=? AND password=?", (regno, password))
        student = c.fetchone()
        conn.close()

        if student:
            session["student_regno"] = regno
            return redirect(url_for("chat"))
        else:
            return render_template("login.html", error="Invalid Register Number or Password")

    return render_template("login.html")

# ======================================================
# 💬 Chatbot (Persistent Chat)
# ======================================================
@app.route("/chat", methods=["GET", "POST"])
def chat():
    regno = session.get("student_regno", "Guest")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT sender, message FROM chats WHERE regno=? ORDER BY id", (regno,))
    chat_history = [{"sender": s, "message": m} for s, m in c.fetchall()]
    conn.close()

    error_message = ""

    if request.method == "POST":
        user_question = request.form.get("message", "").strip()
        user_lower = user_question.lower()

        # Save user message
        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("INSERT INTO chats (regno, sender, message) VALUES (?, ?, ?)", (regno, "user", user_question))
        conn.commit()
        conn.close()

        # Generate bot reply
        if any(word in user_lower for word in ["course", "program", "degree"]):
            bot_reply = predefined_answers["courses"]
        elif any(word in user_lower for word in ["admission", "apply", "enroll"]):
            bot_reply = predefined_answers["admission"]
        elif any(word in user_lower for word in ["fee", "fees", "cost", "tuition"]):
            bot_reply = predefined_answers["fees"]
        elif any(word in user_lower for word in ["where", "location", "place", "address"]):
            bot_reply = predefined_answers["location"]
        elif any(word in user_lower for word in ["about", "college", "university", "scsvmv"]):
            bot_reply = predefined_answers["about"]
        else:
            if not re.search(r"scsvmv|kanchi|kanchipuram|university|college", user_lower):
                bot_reply = "I can only answer questions related to SCSVMV University, Kanchipuram."
            else:
                try:
                    response = co.chat(
                        model="command-a-03-2025",
                        message=user_question,
                        preamble=("You are a helpful chatbot for SCSVMV University, Kanchipuram. "
                                  "Provide short and factual answers about the university. "
                                  "If unrelated, say: 'I can only answer questions related to SCSVMV University, Kanchipuram.'")
                    )
                    bot_reply = response.text.strip()
                except Exception as e:
                    bot_reply = "⚠️ Sorry, I couldn't reach the AI service right now."
                    error_message = str(e)

        # Save bot reply
        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("INSERT INTO chats (regno, sender, message) VALUES (?, ?, ?)", (regno, "bot", bot_reply))
        conn.commit()
        conn.close()

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT sender, message FROM chats WHERE regno=? ORDER BY id", (regno,))
        chat_history = [{"sender": s, "message": m} for s, m in c.fetchall()]
        conn.close()

    return render_template("chat.html", chat_history=chat_history, regno=regno, error=error_message)

# ======================================================
# 🧾 Download Chat as PDF
# ======================================================
@app.route("/download_chat")
def download_chat():
    regno = session.get("student_regno")
    if not regno:
        return redirect(url_for("login"))

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT sender, message FROM chats WHERE regno=? ORDER BY id", (regno,))
    rows = c.fetchall()
    conn.close()

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    pdf.setTitle(f"{regno}_Chat_History")
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, height - 50, f"Chat History - {regno}")
    y = height - 80
    pdf.setFont("Helvetica", 11)

    for sender, message in rows:
        pdf.drawString(50, y, f"{'You' if sender == 'user' else 'Bot'}: {message}")
        y -= 18
        if y < 60:
            pdf.showPage()
            pdf.setFont("Helvetica", 11)
            y = height - 50

    pdf.save()
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name=f"{regno}_chat_history.pdf", mimetype="application/pdf")

# ======================================================
# 🚪 Logout
# ======================================================
@app.route("/logout")
def logout():
    session.pop("student_regno", None)
    return redirect(url_for("home"))

# ======================================================
# 🧹 Reset Chat
# ======================================================
@app.route("/reset")
def reset():
    regno = session.get("student_regno", "Guest")
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("DELETE FROM chats WHERE regno=?", (regno,))
    conn.commit()
    conn.close()
    return redirect(url_for("chat"))

# ======================================================
# 🧑‍💼 Admin Dashboard
# ======================================================
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if "admin_logged_in" not in session:
        if request.method == "POST":
            user = request.form["username"]
            pwd = request.form["password"]
            pwd = hashlib.sha256(pwd.encode()).hexdigest()
            if user == "admin" and pwd == "240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9":
                session["admin_logged_in"] = True
                return redirect(url_for("admin_dashboard"))
            else:
                return render_template("admin.html", login_mode=True, error="Invalid credentials")
        return render_template("admin.html", login_mode=True)
    return redirect(url_for("admin_dashboard"))

@app.route("/admin_dashboard", methods=["GET", "POST"])
def admin_dashboard():
    if "admin_logged_in" not in session:
        return redirect(url_for("admin"))

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM students")
    total_students = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM chats")
    total_chats = c.fetchone()[0]
    c.execute("SELECT COUNT(DISTINCT regno) FROM chats")
    active_users = c.fetchone()[0]
    today = date.today().isoformat()
    c.execute("SELECT COUNT(*) FROM chats WHERE DATE(timestamp)=?", (today,))
    today_chats = c.fetchone()[0]
    c.execute("SELECT * FROM students ORDER BY id DESC")
    students = c.fetchall()
    conn.close()

    success_msg, error_msg = None, None
    if request.method == "POST":
        name = request.form["name"]
        regno = request.form["regno"]
        course = request.form["course"]
        department = request.form["department"]
        password = request.form["password"]
        dob = request.form["dob"]
        try:
            conn = sqlite3.connect("database.db")
            c = conn.cursor()
            c.execute("INSERT INTO students (name, regno, course, department, password, dob) VALUES (?, ?, ?, ?, ?, ?)",
                      (name, regno, course, department, password, dob))
            conn.commit()
            conn.close()
            success_msg = f"✅ Student {name} added successfully!"
        except sqlite3.IntegrityError:
            error_msg = "⚠️ Register number already exists."

    return render_template("admin_dashboard.html",
                           total_students=total_students,
                           total_chats=total_chats,
                           active_users=active_users,
                           today_chats=today_chats,
                           students=students,
                           success=success_msg,
                           error=error_msg)

# ======================================================
# 🧾 Download All Students PDF
# ======================================================
@app.route("/download_students_pdf")
def download_students_pdf():
    if "admin_logged_in" not in session:
        return redirect(url_for("admin"))

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT name, regno, course, department, dob FROM students ORDER BY id ASC")
    students = c.fetchall()
    conn.close()

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    pdf.setTitle("SCSVMV_Student_List")
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(200, height - 50, "SCSVMV University - Student List")
    pdf.setFont("Helvetica", 11)
    y = height - 90

    if not students:
        pdf.drawString(50, y, "No students found.")
    else:
        pdf.drawString(50, y, "Name")
        pdf.drawString(200, y, "Reg. No")
        pdf.drawString(300, y, "Course")
        pdf.drawString(420, y, "Dept.")
        pdf.drawString(500, y, "DOB")
        y -= 20
        pdf.line(50, y, 560, y)
        y -= 15

        for s in students:
            name, regno, course, dept, dob = s
            pdf.drawString(50, y, name[:20])
            pdf.drawString(200, y, regno)
            pdf.drawString(300, y, course[:12])
            pdf.drawString(420, y, dept[:12])
            pdf.drawString(500, y, dob)
            y -= 18
            if y < 60:
                pdf.showPage()
                pdf.setFont("Helvetica", 11)
                y = height - 50

    pdf.save()
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name="SCSVMV_Student_List.pdf", mimetype="application/pdf")

# ======================================================
# 🚪 Admin Logout
# ======================================================
@app.route("/admin_logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("admin"))

# ======================================================
# 🏁 Run App
# ======================================================
if __name__ == "__main__":
    app.run(debug=True, port=8080)
