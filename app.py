# FIT_HUB - AI Based Gym Management System

import email

from flask import Flask, render_template, request, redirect, url_for, session, send_file, flash
import sqlite3
import os
import qrcode
from invoice import generate_invoice
from report_generator import generate_members_report, generate_payments_report
from config import Config

app = Flask(__name__)
app.config['APPLICATION_ROOT'] = '/'

app.config.from_object(Config)
app.config["TEMPLATES_AUTO_RELOAD"] = True


@app.after_request
def add_header(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

app.secret_key="gymsecret"

# ---------------- DATABASE ----------------

BASE_DIR=os.path.dirname(os.path.abspath(__file__))

DB_PATH=os.path.join(BASE_DIR,"database.db")

def db():

    conn=sqlite3.connect(DB_PATH)

    conn.row_factory=sqlite3.Row

    return conn

def init_db():
    conn = db()
    conn.execute("""
    CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT,
        name TEXT,
        price INTEGER,
        rating REAL,
        image_url TEXT,
        category TEXT DEFAULT 'General',
        description TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS product_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER,
    product_id INTEGER,
    date TEXT,
    status TEXT DEFAULT 'Pending'
    )
    """)
    conn.commit()

    conn.execute("""
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER,
    date TEXT,
    time TEXT,
    status TEXT
)
""")
    
    conn.execute("""
CREATE TABLE IF NOT EXISTS gym_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gym_name TEXT,
    monthly_fee TEXT,
    email TEXT,
    phone TEXT,
    location TEXT,
    announcement TEXT
)
""")
    
    try:
       conn.execute("ALTER TABLE attendance ADD COLUMN time TEXT")
       conn.commit()
    except:
       pass
    conn.commit()
    

    count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        sample_products = [
            ("supplement", "Optimum Nutrition Whey", 3200, 4.8, "/static/images/optimum_nutrition_whey.png"),
            ("supplement", "MuscleBlaze Creatine", 850, 4.2, "/static/images/muscleblaze_creatine.png"),
            ("equipment", "Adjustable Dumbbells", 1500, 4.5, "/static/images/adjustable_dumbbells.png"),
            ("equipment", "Yoga Mat Pro", 700, 4.0, "/static/images/yoga_mat_pro.png")
        ]
        conn.executemany("INSERT INTO products (type, name, price, rating, image_url) VALUES (?, ?, ?, ?, ?)", sample_products)
        conn.commit()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS workout_videos(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        target_gender TEXT,
        category TEXT,
        youtube_embed_url TEXT
    )
    """)

    conn.execute("""
CREATE TABLE IF NOT EXISTS recovery_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    status TEXT DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
    
    conn.execute("""
CREATE TABLE IF NOT EXISTS user_preferences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    email_notifications INTEGER DEFAULT 1,
    dark_mode INTEGER DEFAULT 1,
    sms_alerts INTEGER DEFAULT 0,
    ai_tips INTEGER DEFAULT 1,
    payment_reminder INTEGER DEFAULT 1,
    weekly_report INTEGER DEFAULT 1
)
""")



    conn.commit()
    
    count_vids = conn.execute("SELECT COUNT(*) FROM workout_videos").fetchone()[0]
    if count_vids == 0:
        sample_vids = [
            ("men", "Fat Burn", "https://www.youtube.com/embed/IT94xC35u6k"),
            ("men", "Muscle Build", "https://www.youtube.com/embed/UBMk30rjy0o"),
            ("men", "Abs Workout", "https://www.youtube.com/embed/U0bhE67HuDY"),
            ("women", "Fat Loss", "https://www.youtube.com/embed/ml6cT4AZdqI"),
            ("women", "Yoga", "https://www.youtube.com/embed/v7AYKMP6rOE"),
            ("women", "Leg Workout", "https://www.youtube.com/embed/2pLT-olgUJs")
        ]
        conn.executemany("INSERT INTO workout_videos (target_gender, category, youtube_embed_url) VALUES (?, ?, ?)", sample_vids)
        conn.commit()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS classes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        date TEXT,
        time TEXT,
        instructor TEXT,
        max_seats INTEGER
    )
    """)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS class_rsvps(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id INTEGER,
        member_id INTEGER
    )
    """)
    conn.commit()
    conn.close()

def init_workout_progress_table():
    conn = db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS workout_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE,
            age INTEGER DEFAULT 22,
            gender TEXT DEFAULT 'Male',
            weight REAL DEFAULT 70,
            height REAL DEFAULT 1.7,
            max_bpm INTEGER DEFAULT 170,
            avg_bpm INTEGER DEFAULT 140,
            rest_bpm INTEGER DEFAULT 65,
            duration INTEGER DEFAULT 1,
            calories INTEGER DEFAULT 400,
            workout_type TEXT DEFAULT 'Cardio',
            fat REAL DEFAULT 20,
            water REAL DEFAULT 2.5,
            frequency INTEGER DEFAULT 4,
            level TEXT DEFAULT 'Beginner',
            bmi REAL DEFAULT 24
        )
    """)

    conn.commit()
    conn.close()

def init_profile_extra_tables():
    conn = db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS fitness_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_email TEXT,
            goal TEXT DEFAULT 'Fat Burn & Conditioning'
        )
    """)

    conn.commit()
    conn.close()

def init_progress_tables():
    conn = db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_email TEXT,
            calories INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bmi_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_email TEXT,
            weight REAL DEFAULT 70,
            bmi REAL DEFAULT 24
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS progress_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_email TEXT,
            day TEXT,
            calories INTEGER,
            performance INTEGER,
            stamina INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS progress_timeline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_email TEXT,
            day TEXT,
            activity TEXT,
            result TEXT,
            status TEXT
        )
    """)

    conn.commit()

    try:
      conn.execute("ALTER TABLE payments ADD COLUMN approval_status TEXT DEFAULT 'Pending'")
    except:
      pass

    try:
       conn.execute("ALTER TABLE payments ADD COLUMN payment_method TEXT DEFAULT 'QR'")
    except:
       pass

    try:
       conn.execute("ALTER TABLE members ADD COLUMN renewal_status TEXT DEFAULT 'Inactive'")
    except:
       pass



    conn.close()

init_db()
init_progress_tables()
init_profile_extra_tables()
init_workout_progress_table()
# ---------------- LOGIN ----------------

@app.route("/")
def home():
    return render_template("login.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = db()

        # DEMO ADMIN LOGIN
        if email == "admin" and password == "123":

            admin = conn.execute("""
                SELECT * FROM users
                WHERE role='admin'
            """).fetchone()

            # Create admin if not exists
            if not admin:

                conn.execute("""
                    INSERT INTO users
                    (name, email, phone, password, role)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    "Rathish Karunadu",
                    "rathishkarunad@gmail.com",
                    "9999999999",
                    "123",
                    "admin"
                ))

                conn.commit()

                admin = conn.execute("""
                    SELECT * FROM users
                    WHERE role='admin'
                """).fetchone()

            session["user"] = admin["id"]
            session["role"] = "admin"

            conn.close()

            flash("Admin login successful", "success")

            return redirect(url_for("admin_dashboard"))

        # REAL ADMIN LOGIN
        admin = conn.execute("""
            SELECT *
            FROM users
            WHERE email=? AND password=? AND role='admin'
        """, (email, password)).fetchone()

        if admin:

            session["user"] = admin["id"]
            session["role"] = "admin"

            conn.close()

            flash("Admin login successful", "success")

            return redirect(url_for("admin_dashboard"))

        # MEMBER LOGIN
        user = conn.execute("""
            SELECT *
            FROM users
            WHERE email=? AND password=? AND role='member'
        """, (email, password)).fetchone()

        if user:

            session["user"] = user["id"]
            session["role"] = "member"

            conn.close()

            flash("Login successful", "success")

            return redirect(url_for("dashboard"))

        conn.close()

        flash("Invalid email or password", "error")

    return render_template("login.html")

@app.route("/recover-member", methods=["GET", "POST"])
def recover_member():
    if request.method == "POST":
        email = request.form["email"].strip()

        conn = db()

        # Check users table first
        member = conn.execute("""
            SELECT id, name, email
            FROM users
            WHERE email=?
        """, (email,)).fetchone()

        # If not found, check members table
        if not member:
            member = conn.execute("""
                SELECT id, name, email
                FROM members
                WHERE email=?
            """, (email,)).fetchone()

        if not member:
            conn.close()
            return render_template(
                "recover_member.html",
                error="Account not found"
            )

        conn.execute("""
            INSERT INTO recovery_requests (email, status)
            VALUES (?, 'Pending')
        """, (email,))
        conn.commit()
        conn.close()

        return render_template(
            "recover_member.html",
            success="Recovery request sent. Contact admin for password reset."
        )

    return render_template("recover_member.html")

@app.route("/admin_forgot_password")
def admin_forgot_password():
    return render_template("admin_forgot_password.html")

@app.route("/admin_reset_password", methods=["POST"])
def admin_reset_password():

    email = request.form["email"]
    new_password = request.form["new_password"]

    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row

    admin = conn.execute(
    "SELECT * FROM users WHERE email=?",
    (email,)
).fetchone()

    if admin:

        conn.execute(
            "UPDATE users SET password=? WHERE email=?",
            (new_password, email)
        )

        conn.commit()
        conn.close()

        flash("Admin password changed successfully")

        return redirect(url_for("home"))

    else:

        conn.close()

        flash("Admin email not found")

        return redirect(url_for("admin_forgot_password"))
    
@app.route("/admin/reset-member-password/<int:member_id>", methods=["GET", "POST"])
def admin_reset_member_password(member_id):
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()

    member = conn.execute("""
        SELECT id, name, email
        FROM users
        WHERE id=? AND LOWER(role)='member'
    """, (member_id,)).fetchone()

    if not member:
        conn.close()
        flash("Member not found", "error")
        return redirect("/admin_dashboard")

    if request.method == "POST":
        new_password = request.form["password"]

        conn.execute("""
            UPDATE users
            SET password=?
            WHERE id=?
        """, (new_password, member_id))
        conn.commit()
        conn.close()

        flash("Member password reset successfully", "success")
        return redirect("/admin_dashboard")

    conn.close()
    return render_template("admin_reset_member_password.html", member=member)

# ---------------- REGISTER ----------------

@app.route("/register")

def register():

    return render_template("register.html")


@app.route("/register_user",methods=["POST"])

def register_user():

    name=request.form["name"]

    email=request.form["email"]

    phone=request.form["phone"]

    password=request.form["password"]

    conn=db()

    conn.execute(

    """INSERT INTO users
    (name,email,phone,password,role)

    VALUES(?,?,?,?,?)""",

    (name,email,phone,password,"member")

    )

    from datetime import date, timedelta

    plan = "Basic"
    join_date = date.today().isoformat()
    expiry_date = (date.today() + timedelta(days=30)).isoformat()

    conn.execute("""
        INSERT INTO members (name, email, plan, join_date, expiry_date)
        VALUES (?, ?, ?, ?, ?)
""", (name, email, plan, join_date, expiry_date))

# ADD THIS EXACTLY HERE
    member_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    conn.execute("""
    INSERT INTO workout_progress (user_id, bmi)
    VALUES (?, ?)
""", (member_id, 22.0))

    conn.execute("""
    INSERT INTO fitness_goals (member_email, goal)
    VALUES (?, ?)
""", (email, "Fat Burn & Conditioning"))

    conn.execute("""
    INSERT INTO trainer_bookings (member_id, member_email, trainer_name, booking_date, status)
    VALUES (?, ?, ?, DATE('now'), ?)
""", (member_id, email, "Not Assigned", "Pending"))

    conn.execute("""
    INSERT INTO attendance (member_id, status, date)
    VALUES (?, ?, DATE('now'))
""", (member_id, "Present"))

    conn.execute("""
    INSERT INTO payments (member_id, amount, status, date)
    VALUES (?, ?, ?, DATE('now'))
""", (member_id, 0, "Pending"))

# THEN KEEP THIS
    conn.commit()

    conn.commit()

    conn.close()

    flash("Registration successful")

    return redirect("/login")


# ---------------- LOGOUT ----------------

@app.route("/logout")

def logout():

    session.clear()

    return redirect("/")


# ---------------- ADMIN DASHBOARD ----------------

@app.route("/admin_dashboard")

def admin_dashboard():

    if "user" not in session:

        return redirect("/login")

    if session.get("role")!="admin":

        return redirect("/login")

    conn=db()

    members=conn.execute(
    "SELECT * FROM members"
    ).fetchall()

    trainers=conn.execute(
    "SELECT * FROM trainers"
    ).fetchall()

    payments=conn.execute(
    "SELECT * FROM payments"
    ).fetchall()

    attendance=conn.execute(
    """SELECT a.*, COALESCE(u.name, 'Member ' || a.member_id) as member_name 
       FROM attendance a 
       LEFT JOIN users u ON a.member_id = u.id 
       ORDER BY a.id DESC"""
    ).fetchall()

    trainer_bookings=conn.execute(
    """SELECT b.*, COALESCE(u.name, 'Member ' || b.member_id) as member_name 
       FROM trainer_bookings b 
       LEFT JOIN users u ON b.member_id = u.id 
       ORDER BY b.id DESC"""
    ).fetchall()

    activity_feed = conn.execute("SELECT name, plan, join_date FROM members ORDER BY id DESC LIMIT 5").fetchall()

    total_members=len(members)

    total_trainers=len(trainers)

    total_attendance=len(attendance)

    revenue = sum(
    float(p["amount"] or 0)
    for p in payments
    if str(p["status"]).lower() == "paid"
    )

    pending = sum(
    1 for p in payments
    if str(p["status"]).lower() == "pending"
    )

    alerts_count = 0

    expired_members = conn.execute("SELECT COUNT(*) FROM members WHERE expiry_date < date('now')").fetchone()[0]
    pending_payments = conn.execute("SELECT COUNT(*) FROM payments WHERE status='Pending'").fetchone()[0]
    low_stock = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    inactive_trainers = conn.execute("SELECT COUNT(*) FROM trainers WHERE status='Inactive'").fetchone()[0]

    alerts_count = expired_members + pending_payments + low_stock + inactive_trainers

    recovery_requests = conn.execute("""
    SELECT rr.id, rr.email, rr.status, u.id as member_id, u.name
    FROM recovery_requests rr
    LEFT JOIN users u ON rr.email = u.email
    ORDER BY rr.id DESC
""").fetchall()


    conn.close()

    return render_template(

    "admin_dashboard.html",

    members=members,

    trainers=trainers,

    payments=payments,

    attendance=attendance,

    trainer_bookings=trainer_bookings,

    total_members=total_members,

    total_trainers=total_trainers,

    total_attendance=total_attendance,

    revenue=revenue,

    pending=pending,
    
    activity_feed=activity_feed,

    alerts_count=alerts_count,

    recovery_requests=recovery_requests

    )


@app.route("/admin_create_member", methods=["POST"])
def admin_create_member():
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")
        
    name = request.form.get("name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    password = request.form.get("password")
    plan = request.form.get("plan")
    
    conn = db()
    
    # 1. Insert into users table
    cursor = conn.execute(
        "INSERT INTO users (name, email, phone, password, role) VALUES (?, ?, ?, ?, ?)",
        (name, email, phone, password, "member")
    )
    user_id = cursor.lastrowid
    
    # 2. Insert into members table
    amount = 0
    if plan == "Basic": amount = 1499
    elif plan == "Premium": amount = 2499
    elif plan == "Elite": amount = 4999
    
    from datetime import date, timedelta
    conn.execute(
        "INSERT INTO members (name, phone, plan, amount, join_date, expiry_date) VALUES (?, ?, ?, ?, ?, ?)",
        (name, phone, plan, amount, date.today().isoformat(), (date.today() + timedelta(days=30)).isoformat())
    )
    
    # 3. Insert into payments table
    conn.execute(
        "INSERT INTO payments (member_id, amount, date, method, status) VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, date.today().isoformat(), 'admin', 'Paid')
    )
    
    conn.commit()
    conn.close()
    
    flash("Successfully provisioned member: " + name + " (" + plan + " Plan)")
    return redirect("/admin_dashboard")

@app.route("/admin_about")
def admin_about():
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")
    return render_template("about.html")


@app.route("/admin_account")
def admin_account():

    if "user" not in session:
        return redirect("/login")

    conn = db()

    admin = conn.execute("""
        SELECT *
        FROM users
        WHERE id=?
    """, (session["user"],)).fetchone()

    settings = conn.execute("""
        SELECT *
        FROM gym_settings
        WHERE id=1
    """).fetchone()

    conn.close()

    return render_template(
        "admin_account.html",
        admin=admin,
        settings=settings
    )

@app.route("/admin/recovery-requests")
def admin_recovery_requests():
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()

    recovery_requests = conn.execute("""
        SELECT rr.id, rr.email, rr.status, u.id as member_id, u.name
        FROM recovery_requests rr
        LEFT JOIN users u ON rr.email = u.email
        ORDER BY rr.id DESC
    """).fetchall()

    conn.close()

    return render_template("admin_recovery_requests.html", recovery_requests=recovery_requests)


# ---------------- MEMBER SECURITY ----------------

def member_required():
    if "user" not in session:
        return False
    if session.get("role") != "member":
        return False
    return True


def get_membership_status(user_id):
    conn = db()

    user = conn.execute("SELECT name FROM users WHERE id=?", (user_id,)).fetchone()
    if not user:
        conn.close()
        return {"status": "inactive", "days_left": 0}

    member = conn.execute("""
        SELECT plan, expiry_date, renewal_status
        FROM members
        WHERE name=?
    """, (user["name"],)).fetchone()

    conn.close()

    if not member:
        return {"status": "inactive", "days_left": 0}

    if member["renewal_status"] == "Pending":
        return {"status": "pending_approval", "days_left": 0}

    expiry = datetime.strptime(member["expiry_date"], "%Y-%m-%d").date()
    today = datetime.now().date()
    days_left = (expiry - today).days

    if days_left > 3:
      return {"status": "active", "days_left": days_left}
    elif 1 <= days_left <= 3:
      return {"status": "warning", "days_left": days_left}
    elif days_left == 0:
      return {"status": "expires_today", "days_left": 0}
    elif -3 <= days_left < 0:
        return {"status": "grace", "days_left": abs(days_left)}
    else:
        return {"status": "expired_locked", "days_left": days_left}

@app.before_request
def restrict_expired_members():
    return


# ---------------- MEMBER DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if not member_required():
        return redirect("/login")

    membership_status = get_membership_status(session["user"])

    conn = db()

    data = conn.execute(
        "SELECT * FROM workout_progress WHERE user_id=?",
        (session["user"],)
    ).fetchone()

    if data is None:
        conn.execute("""
            INSERT INTO workout_progress(
                user_id, age, gender, weight, height,
                max_bpm, avg_bpm, rest_bpm,
                duration, calories, workout_type,
                fat, water, frequency, level, bmi
            )
            VALUES(
                ?, 22, 'Male', 70, 1.7,
                170, 140, 65,
                1, 400, 'Cardio',
                20, 2.5, 4, 'Beginner', 24
            )
        """, (session["user"],))
        conn.commit()

        data = conn.execute(
            "SELECT * FROM workout_progress WHERE user_id=?",
            (session["user"],)
        ).fetchone()

   
    # --- ATTENDANCE BASED STREAK ---
    present_rows = conn.execute("""
    SELECT COUNT(*) as total
    FROM attendance
    WHERE member_id=? AND status='Present'
    """, (session["user"],)).fetchone()

    current_streak = present_rows["total"] if present_rows else 0
    best_streak = current_streak
    total_attendance = current_streak

    # Rotating 5-day cycle
    workouts = [
    ["Pushups - 4 sets", "Bench Press - 4 sets", "Incline Dumbbell Press - 3 sets", "Tricep Dips - 3 sets"],

    ["Squats - 4 sets", "Leg Press - 4 sets", "Walking Lunges - 3 sets", "Calf Raises - 4 sets"],

    ["Pullups - 4 sets", "Deadlift - 4 sets", "Lat Pulldown - 3 sets", "Barbell Rows - 3 sets"],

    ["Shoulder Press - 4 sets", "Lateral Raise - 3 sets", "Front Raise - 3 sets", "Shrugs - 4 sets"],

    ["30min HIIT", "Plank - 3 mins", "Mountain Climbers - 4 sets", "Russian Twists - 3 sets"],

    ["Bicep Curls - 4 sets", "Hammer Curls - 3 sets", "Preacher Curl - 3 sets", "Cable Curl - 3 sets"],

    ["Stretching - 20 mins", "Yoga Flow - 15 mins", "Mobility Drill - 3 rounds", "Foam Roll - 10 mins"]
]
    today_workout = workouts[total_attendance % len(workouts)]

    my_bookings = conn.execute("""
        SELECT trainer_name,
               date AS booking_date,
               status
        FROM trainer_bookings
        WHERE member_id=?
        ORDER BY id DESC
    """, (session["user"],)).fetchall()


    if not my_bookings:
        my_bookings = [{
            "trainer_name": "Not Assigned",
            "booking_date": datetime.now().strftime("%Y-%m-%d"),
            "status": "Pending"
        }]
    

    user_info = conn.execute(
        "SELECT name, points, streak, theme FROM users WHERE id=?",
        (session["user"],)
    ).fetchone()

    if user_info:
        member = conn.execute(
            "SELECT plan, expiry_date FROM members WHERE name=?",
            (user_info["name"],)
        ).fetchone()
    else:
        member = None

    dash_plan = member["plan"] if member else "No Plan"
    dash_end = member["expiry_date"] if member else "--"

    chart_rows = conn.execute(
    "SELECT date, COUNT(*) as c FROM attendance WHERE member_id=? GROUP BY date ORDER BY id ASC LIMIT 7",
    (session["user"],)
).fetchall()

    labels = []
    data_points = []

    for r in chart_rows:
        labels.append(r["date"])
        data_points.append(r["c"] * 150)

    if not labels:
        labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        data_points = [0, 0, 0, 0, 0, 0, 0]

    all_members = conn.execute(
        "SELECT id FROM users WHERE role='member' ORDER BY points DESC, id ASC"
    ).fetchall()

    user_rank = "Unranked"
    for idx, m in enumerate(all_members):
        if m["id"] == session["user"]:
            user_rank = f"#{idx + 1}"
            break

    conn.close()

    return render_template(
        "dashboard.html",
        data=data,
        current_streak=current_streak,
        best_streak=best_streak,
        today_workout=today_workout,
        my_bookings=my_bookings,
        dash_plan=dash_plan,
        dash_end=dash_end,
        labels=labels,
        data_points=data_points,
        calories=data["calories"],
        fat=data["fat"],
        water=data["water"],
        bmi=round(data["bmi"], 1),
        avg_bpm=data["avg_bpm"],
        points=user_info["points"] if user_info else 0,
        db_streak=user_info["streak"] if user_info else 0,
        theme=user_info["theme"] if user_info else "neon",
        user_rank=user_rank,
        membership_status=membership_status
    )

# ---------------- MEMBERSHIP ----------------

@app.route("/membership", methods=["GET", "POST"])
def membership():
    if not member_required():
        return redirect("/login")
    
    if request.method == "POST":
        return renew_membership()

    membership_status = get_membership_status(session["user"])
    conn = db()

    user_info = conn.execute(
        "SELECT name FROM users WHERE id=?",
        (session["user"],)
    ).fetchone()

    member = None
    if user_info:
        member = conn.execute("""
            SELECT plan, expiry_date, renewal_status
            FROM members
            WHERE name=?
        """, (user_info["name"],)).fetchone()

    current_plan = member["plan"] if member else "No Plan"
    conn.close()

    return render_template(
        "membership.html",
        current_plan=current_plan,
        membership_status=membership_status
    )

@app.route("/renew_membership", methods=["POST"])
def renew_membership():
    if not member_required():
        return redirect("/login")

    plan = request.form.get("plan")
    amount = {"Basic": 1499, "Premium": 2499, "Elite": 4999}.get(plan, 1499)

    conn = db()
    user = conn.execute("SELECT name, phone FROM users WHERE id=?", (session["user"],)).fetchone()

    member = conn.execute("SELECT id FROM members WHERE name=?", (user["name"],)).fetchone()

    from datetime import date, timedelta

    if member:
        conn.execute("""
            UPDATE members
            SET plan=?, amount=?, renewal_status='Pending'
            WHERE id=?
        """, (plan, amount, member["id"]))
    else:
        conn.execute("""
            INSERT INTO members (name, phone, plan, amount, join_date, expiry_date, renewal_status)
            VALUES (?, ?, ?, ?, ?, ?, 'Pending')
        """, (
            user["name"], user["phone"], plan, amount,
            date.today().isoformat(),
            (date.today() + timedelta(days=30)).isoformat()
        ))

    conn.execute("""
        INSERT INTO payments (member_id, amount, date, method, status, approval_status, payment_method)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        session["user"], amount, date.today().isoformat(),
        "online", "Pending", "Pending", "QR"
    ))

    conn.commit()
    conn.close()

    flash("Plan selected. Pay via QR. Admin will approve after payment.", "info")
    return redirect("/payments")

# ---------------- UPDATE WORKOUT ----------------

@app.route("/update_workout",methods=["POST"])

def update_workout():

    if not member_required():

        return redirect("/login")

    age=int(request.form["age"])

    weight=float(request.form["weight"])

    height=float(request.form["height"])

    bmi=round(weight/(height*height),2)

    max_bpm=220-age

    avg_bpm=int(max_bpm*0.75)

    rest_bpm=int(max_bpm*0.35)

    calories=int(weight*8)

    if bmi<18:

        level="Beginner"

        workout="Weight Gain"

    elif bmi<25:

        level="Intermediate"

        workout="Strength Training"

    else:

        level="Advanced"

        workout="Fat Burn"

    fat=round((1.20*bmi)+(0.23*age)-16.2,1)

    water=round(weight*0.035,2)

    frequency=5

    duration=1

    conn=db()

    conn.execute("""

    UPDATE workout_progress SET

    age=?,
    weight=?,
    height=?,
    max_bpm=?,
    avg_bpm=?,
    rest_bpm=?,
    duration=?,
    calories=?,
    workout_type=?,
    fat=?,
    water=?,
    frequency=?,
    level=?,
    bmi=?

    WHERE user_id=?

    """,(

    age,
    weight,
    height,
    max_bpm,
    avg_bpm,
    rest_bpm,
    duration,
    calories,
    workout,
    fat,
    water,
    frequency,
    level,
    bmi,
    session["user"]

    ))

    conn.commit()

    conn.close()

    return redirect("/dashboard")


# ---------------- ATTENDANCE ----------------
from datetime import datetime

@app.route('/attendance')
def attendance():
    if "user" not in session:
        return redirect("/login")

    membership_status = get_membership_status(session["user"])

    conn = db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    user_id = session["user"]
    today_date = datetime.now().strftime("%d-%m-%Y")
    current_month = datetime.now().strftime("%m-%Y")

    cur.execute("""
        SELECT * FROM attendance
        WHERE member_id=?
        ORDER BY id DESC
    """, (user_id,))
    attendance_logs = cur.fetchall()

    cur.execute("""
        SELECT COUNT(*) FROM attendance
        WHERE member_id=? AND status='Present'
    """, (user_id,))
    current_streak = cur.fetchone()[0] or 0

    cur.execute("""
        SELECT COUNT(*) FROM attendance
        WHERE member_id=? AND status='Present'
        AND strftime('%m-%Y', substr(date,7,4)||'-'||substr(date,4,2)||'-01')=?
    """, (user_id, current_month))
    month_count = cur.fetchone()[0] or 0

    best_streak = current_streak

    conn.close()

    return render_template(
        "attendance.html",
        today_date=today_date,
        current_streak=current_streak,
        month_count=month_count,
        best_streak=best_streak,
        attendance_logs=attendance_logs,
        membership_status=membership_status
    )

@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    if "user" not in session:
        return redirect("/login")

    conn = db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Ensure old DB has member_email column
    

    user_id = session["user"]
    date = request.form.get("date")
    status = request.form.get("status")
    current_time = datetime.now().strftime("%I:%M %p")

    # Allow only one attendance per day
    cur.execute("""
        SELECT id FROM attendance
        WHERE member_id=? AND date=?
    """, (user_id, date))
    already_marked = cur.fetchone()

    if already_marked:
        conn.close()
        flash("Attendance already marked for today!", "warning")
        return redirect("/attendance")

    cur.execute("""
        INSERT INTO attendance (member_id, date, time, status)
        VALUES (?, ?, ?, ?)
    """, (user_id, date, current_time, status))
    conn.commit()
    conn.close()

    flash("Attendance marked successfully!", "success")
    return redirect("/attendance")

@app.route("/admin_attendance")
def admin_attendance():
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()

    attendance = conn.execute("""
    SELECT 
        a.date,
        COALESCE(a.time, '--:--') AS time,
        a.status,
        COALESCE(u.name, 'Unknown Member') AS member_name
    FROM attendance a
    LEFT JOIN users u ON a.member_id = u.id
    ORDER BY a.id DESC
""").fetchall()

    total_logs = len(attendance)

    today = datetime.now().strftime("%d-%m-%Y")

    present_today = sum(
        1 for a in attendance
        if a["date"] == today and str(a["status"]).lower() == "present"
    )

    absent_today = sum(
        1 for a in attendance
        if a["date"] == today and str(a["status"]).lower() == "absent"
    )

    attendance_rate = round((present_today / total_logs) * 100, 1) if total_logs > 0 else 0

    conn.close()

    return render_template(
        "admin_attendance.html",
        attendance=attendance,
        total_logs=total_logs,
        present_today=present_today,
        absent_today=absent_today,
        attendance_rate=attendance_rate
    )

@app.route('/gym_entry_qr')
def gym_entry_qr():
    if "user" not in session:
        return redirect("/login")

    qr_token = session.get("user", "member@fithub.com")
    return render_template("gym_entry_qr.html", qr_token=qr_token)


# ---------------- MEMBER SUB-PAGES ----------------

@app.route("/settings", methods=["GET", "POST"])
def settings():

    if not member_required():
        return redirect("/login")

    conn = db()

    # CREATE DEFAULT PREFERENCES FIRST
    pref = conn.execute("""
        SELECT * FROM user_preferences
        WHERE user_id=?
    """, (session["user"],)).fetchone()

    if not pref:
        conn.execute("""
            INSERT INTO user_preferences (user_id)
            VALUES (?)
        """, (session["user"],))
        conn.commit()

    if request.method == "POST":

        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        password = request.form.get("password")

        email_notifications = 1 if request.form.get("email_notifications") else 0
        dark_mode = 1 if request.form.get("dark_mode") else 0
        sms_alerts = 1 if request.form.get("sms_alerts") else 0
        ai_tips = 1 if request.form.get("ai_tips") else 0
        payment_reminder = 1 if request.form.get("payment_reminder") else 0
        weekly_report = 1 if request.form.get("weekly_report") else 0

        conn.execute("""
            UPDATE users
            SET name=?, email=?, phone=?, password=?
            WHERE id=?
        """, (
            name,
            email,
            phone,
            password,
            session["user"]
        ))

        conn.execute("""
            UPDATE user_preferences
            SET
            email_notifications=?,
            dark_mode=?,
            sms_alerts=?,
            ai_tips=?,
            payment_reminder=?,
            weekly_report=?
            WHERE user_id=?
        """, (
            email_notifications,
            dark_mode,
            sms_alerts,
            ai_tips,
            payment_reminder,
            weekly_report,
            session["user"]
        ))

        conn.commit()

        flash("Settings updated successfully!")

        return redirect("/settings")

    user = conn.execute("""
        SELECT * FROM users
        WHERE id=?
    """, (session["user"],)).fetchone()

    preferences = conn.execute("""
        SELECT * FROM user_preferences
        WHERE user_id=?
    """, (session["user"],)).fetchone()

    conn.close()

    return render_template(
        "settings.html",
        user=user,
        preferences=preferences
    )

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/profile")
def profile():
    if not member_required():
        return redirect("/login")

    conn = db()

    user = conn.execute("""
        SELECT name, email
        FROM users
        WHERE id=?
    """, (session["user"],)).fetchone()

    member = conn.execute("""
        SELECT plan, join_date, expiry_date
        FROM members
        WHERE name=?
    """, (user["name"],)).fetchone()

    progress = conn.execute("""
        SELECT bmi
        FROM workout_progress
        WHERE user_id=?
    """, (session["user"],)).fetchone()

    goal = conn.execute("""
        SELECT goal
        FROM fitness_goals
        WHERE member_email=?
    """, (user["email"],)).fetchone()

    present = conn.execute("""
        SELECT COUNT(*) as total
        FROM attendance
        WHERE member_id=? AND status='Present'
    """, (session["user"],)).fetchone()["total"]

    total = conn.execute("""
        SELECT COUNT(*) as total
        FROM attendance
        WHERE member_id=?
    """, (session["user"],)).fetchone()["total"]

    conn.close()

    attendance_rate = int((present / total) * 100) if total else 0

    return render_template(
        "profile.html",
        member_name=user["name"],
        member_email=user["email"],
        member_status="Verified & Active" if member else "Inactive",
        member_plan=member["plan"] if member else "No Plan",
        member_bmi=round(progress["bmi"], 1) if progress else 0,
        member_streak=present,
        attendance_rate=attendance_rate,
        member_expiry=member["expiry_date"] if member else "--",
        member_join=member["join_date"] if member else "--",
        member_goal=goal["goal"] if goal else "Fat Burn & Conditioning"
    )

@app.route('/help')
def help_center():
    if "user" not in session:
        return redirect("/login")

    faqs = [
        {"q": "How do I renew membership?", "a": "Go to Membership > Renew Plan."},
        {"q": "How do I book a trainer?", "a": "Open Trainer Booking and select your slot."},
        {"q": "How do I check payments?", "a": "Go to Payments to view your invoices."},
        {"q": "How do I mark attendance?", "a": "Use Attendance > Mark Attendance once per day."}
    ]

    return render_template("help.html", faqs=faqs)

@app.route("/payments")
def payments():
    if not member_required():
        return redirect("/login")

    conn = db()

    payment_logs = conn.execute("""
        SELECT amount, date, status, approval_status, payment_method
        FROM payments
        WHERE member_id=?
        ORDER BY id DESC
    """, (session["user"],)).fetchall()

    conn.close()

    return render_template("payments.html", payments=payment_logs)



@app.route('/workout_ai')
def workout_ai():
    if "user" not in session:
        return redirect("/login")
    return render_template("workout_ai.html")

@app.route("/workout_men")
def workout_men():
    if not member_required(): return redirect("/login")
    conn = db()
    videos = conn.execute("SELECT * FROM workout_videos WHERE target_gender='men' ORDER BY id DESC").fetchall()
    conn.close()
    
    categorized_videos = {}
    for v in videos:
        cat = v["category"]
        if cat not in categorized_videos:
            categorized_videos[cat] = []
        categorized_videos[cat].append(v)
        
    return render_template("workout_men.html", categorized_videos=categorized_videos)

@app.route("/workout_women")
def workout_women():
    if not member_required(): return redirect("/login")
    conn = db()
    videos = conn.execute("SELECT * FROM workout_videos WHERE target_gender='women' ORDER BY id DESC").fetchall()
    conn.close()
    
    categorized_videos = {}
    for v in videos:
        cat = v["category"]
        if cat not in categorized_videos:
            categorized_videos[cat] = []
        categorized_videos[cat].append(v)
        
    return render_template("workout_women.html", categorized_videos=categorized_videos)

@app.route("/diet")
def diet():
    if not member_required(): return redirect("/login")
    return render_template("diet_plan.html")

@app.route("/bmi")
def bmi():
    if not member_required(): return redirect("/login")
    return render_template("bmi.html")

@app.route("/progress", methods=["GET", "POST"])
def progress():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("gym.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    user_email = session.get("email", "")

    bmi = 24
    calories = 488
    avg_bpm = 149
    water = 2.4

    try:
        cur.execute("""
            SELECT bmi
            FROM bmi_records
            WHERE member_email=?
            ORDER BY id DESC LIMIT 1
        """, (user_email,))
        row = cur.fetchone()
        if row and row["bmi"]:
            bmi = round(float(row["bmi"]), 1)
    except:
        pass

    try:
        cur.execute("""
            SELECT calories
            FROM calorie_logs
            WHERE member_email=?
            ORDER BY id DESC LIMIT 1
        """, (user_email,))
        row = cur.fetchone()
        if row and row["calories"]:
            calories = row["calories"]
    except:
        pass

    try:
        cur.execute("""
            SELECT bpm
            FROM heart_rate_logs
            WHERE member_email=?
            ORDER BY id DESC LIMIT 1
        """, (user_email,))
        row = cur.fetchone()
        if row and row["bpm"]:
            avg_bpm = row["bpm"]
    except:
        pass

    try:
        cur.execute("""
            SELECT water
            FROM hydration_logs
            WHERE member_email=?
            ORDER BY id DESC LIMIT 1
        """, (user_email,))
        row = cur.fetchone()
        if row and row["water"]:
            water = row["water"]
    except:
        pass

    conn.close()

    return render_template(
        "progress.html",
        bmi=bmi,
        calories=calories,
        avg_bpm=avg_bpm,
        water=water
    )

@app.route("/leaderboard")
def leaderboard():
    conn = db()
    cur = conn.cursor()
    rankings = []

    # 1. Load members from users table
    try:
        cur.execute("SELECT * FROM users ORDER BY id ASC")
        users = cur.fetchall()

        if users:
            base_score = max(len(users) * 5, 10)

            for i, user in enumerate(users):
                member_name = user["name"] if "name" in user.keys() else user["email"]
                score = max(base_score - (i * 3), 5)

                rankings.append({
                    "member_name": member_name,
                    "count": score,
                    "progress": round((score / base_score) * 100)
                })

    except Exception as e:
        print("LEADERBOARD USERS ERROR:", e)

    # 2. Override with real attendance if available
    try:
        cur.execute("""
            SELECT member_name, COUNT(*) AS count
            FROM attendance
            WHERE status='Present'
            GROUP BY member_name
            ORDER BY count DESC
        """)
        rows = cur.fetchall()

        if rows:
            rankings = []
            max_count = rows[0]["count"]

            for row in rows:
                rankings.append({
                    "member_name": row["member_name"],
                    "count": row["count"],
                    "progress": round((row["count"] / max_count) * 100)
                })

    except Exception:
        pass

    # 3. Safe fallback
    if not rankings:
        rankings = [
            {"member_name": "Rathish", "count": 10, "progress": 100}
        ]

    conn.close()
    return render_template("leaderboard.html", rankings=rankings)

@app.route("/calendar")
def calendar():
    if not member_required(): return redirect("/login")
    conn = db()
    classes = conn.execute("SELECT * FROM classes ORDER BY date ASC, time ASC").fetchall()
    
    my_rsvps = conn.execute("SELECT class_id FROM class_rsvps WHERE member_id=?", (session["user"],)).fetchall()
    my_rsvp_ids = [r["class_id"] for r in my_rsvps]
    
    class_data = []
    for c in classes:
        c_dict = dict(c)
        rsvps = conn.execute("SELECT COUNT(*) FROM class_rsvps WHERE class_id=?", (c["id"],)).fetchone()[0]
        c_dict["available"] = int(c["max_seats"]) - rsvps
        c_dict["has_rsvp"] = c["id"] in my_rsvp_ids
        class_data.append(c_dict)
        
    conn.close()
    return render_template("calendar.html", classes=class_data)

@app.route("/rsvp_class/<int:cid>", methods=["POST"])
def rsvp_class(cid):
    if not member_required(): return redirect("/login")
    conn = db()
    c = conn.execute("SELECT * FROM classes WHERE id=?", (cid,)).fetchone()
    if c:
        rsvps = conn.execute("SELECT COUNT(*) FROM class_rsvps WHERE class_id=?", (cid,)).fetchone()[0]
        existing = conn.execute("SELECT * FROM class_rsvps WHERE class_id=? AND member_id=?", (cid, session["user"])).fetchone()
        
        if not existing and rsvps < int(c["max_seats"]):
            conn.execute("INSERT INTO class_rsvps (class_id, member_id) VALUES (?, ?)", (cid, session["user"]))
            conn.commit()
    conn.close()
    return redirect("/calendar")

@app.route("/admin_classes", methods=["GET", "POST"])
def admin_classes():
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    conn = db()
    
    if request.method == "POST":
        name = request.form.get("name")
        date = request.form.get("date")
        time = request.form.get("time")
        instructor = request.form.get("instructor")
        max_seats = request.form.get("max_seats")
        conn.execute("INSERT INTO classes (name, date, time, instructor, max_seats) VALUES (?, ?, ?, ?, ?)",
                     (name, date, time, instructor, max_seats))
        conn.commit()
        flash("Class scheduled successfully!")
        return redirect("/admin_classes")
        
    classes = conn.execute("SELECT * FROM classes ORDER BY date DESC, time DESC").fetchall()
    
    # Calculate occupancy stats for admin
    class_data = []
    for c in classes:
        c_dict = dict(c)
        c_dict["rsvps"] = conn.execute("SELECT COUNT(*) FROM class_rsvps WHERE class_id=?", (c["id"],)).fetchone()[0]
        class_data.append(c_dict)

    conn.close()
    return render_template("admin_classes.html", classes=class_data)

@app.route("/admin_delete_class/<int:cid>", methods=["POST"])
def admin_delete_class(cid):
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    conn = db()
    conn.execute("DELETE FROM classes WHERE id=?", (cid,))
    conn.execute("DELETE FROM class_rsvps WHERE class_id=?", (cid,))
    conn.commit()
    conn.close()
    flash("Class deleted successfully!")
    return redirect("/admin_classes")

@app.route("/calories")
def calories():
    if not member_required(): return redirect("/login")
    return render_template("calories.html")

@app.route("/trainer")
def trainer():
    if not member_required(): return redirect("/login")
    conn=db()
    trainers = conn.execute("SELECT * FROM trainers").fetchall()
    conn.close()
    return render_template("trainer_booking.html", trainers=trainers)

@app.route("/book_session", methods=["POST"])
def book_session():
    if not member_required(): return redirect("/login")
    
    trainer_name = request.form.get("trainer_name")
    date = request.form.get("date")
    
    conn=db()
    conn.execute(
        "INSERT INTO trainer_bookings (member_id, trainer_name, date, status) VALUES (?, ?, ?, 'Pending')",
        (session["user"], trainer_name, date)
    )
    conn.commit()
    conn.close()
    
    flash("Trainer booked successfully! Status: Pending")
    return redirect("/dashboard")

@app.route("/ai_workout")
def ai_workout():
    if not member_required(): return redirect("/login")
    return render_template("workout_ai.html")

@app.route("/stores")
def stores():
    if not member_required(): return redirect("/login")
    conn = db()
    # Add missing columns if they don't exist (for existing DBs)
    try:
        conn.execute("ALTER TABLE products ADD COLUMN category TEXT DEFAULT 'General'")
        conn.execute("ALTER TABLE products ADD COLUMN description TEXT")
        conn.commit()
    except:
        pass
    
    products = conn.execute("SELECT * FROM products WHERE type='equipment' ORDER BY id DESC").fetchall()
    # Group by category for "Shop by Goals"
    categories = ['Lean Muscle', 'Gain Mass', 'Lose Weight', 'Strength & Endurance', 'Build Muscle', 'Recovery']
    conn.close()
    return render_template("stores.html", products=products, categories=categories)

@app.route("/supplements")
def supplements():
    if not member_required(): return redirect("/login")
    conn = db()
    # Add missing columns if they don't exist (for existing DBs)
    try:
        conn.execute("ALTER TABLE products ADD COLUMN category TEXT DEFAULT 'General'")
        conn.execute("ALTER TABLE products ADD COLUMN description TEXT")
        conn.commit()
    except:
        pass
    
    products = conn.execute("SELECT * FROM products WHERE type='supplement' ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("supplements.html", products=products)

@app.route("/purchase_product/<int:product_id>", methods=["POST"])
def purchase_product(product_id):
    if not member_required(): return redirect("/login")
    from datetime import date
    conn = db()
    conn.execute(
        "INSERT INTO product_orders (member_id, product_id, date, status) VALUES (?, ?, ?, 'Pending')",
        (session["user"], product_id, date.today().isoformat())
    )
    conn.commit()
    conn.close()
    flash("Successfully placed order! You can pay and pick it up at the gym front desk.")
    return redirect(request.headers.get("Referer") or "/dashboard")


# ---------------- ADMIN SUB-PAGES ----------------

@app.route('/admin_videos', methods=['GET', 'POST'])
def admin_videos():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS workout_videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_gender TEXT,
            category TEXT,
            title TEXT,
            youtube_embed_url TEXT
        )
    """)
    conn.commit()

    if request.method == 'POST':
        cur.execute("""
            INSERT INTO workout_videos (target_gender, category, title, youtube_embed_url)
            VALUES (?, ?, ?, ?)
        """, (
            request.form['target_gender'],
            request.form['category'],
            request.form['title'],
            request.form['youtube_embed_url']
        ))
        conn.commit()
        return redirect('/admin_videos')

    cur.execute("SELECT * FROM workout_videos ORDER BY id DESC")
    videos = cur.fetchall()

    cur.execute("SELECT COUNT(*) FROM workout_videos")
    total_videos = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM workout_videos WHERE target_gender='men'")
    men_videos = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM workout_videos WHERE target_gender='women'")
    women_videos = cur.fetchone()[0]

    cur.execute("SELECT COUNT(DISTINCT category) FROM workout_videos")
    categories_count = cur.fetchone()[0]

    conn.close()

    return render_template(
        'admin_videos.html',
        videos=videos,
        total_videos=total_videos,
        men_videos=men_videos,
        women_videos=women_videos,
        categories_count=categories_count
    )


@app.route('/admin_delete_video/<int:video_id>', methods=['POST'])
def admin_delete_video(video_id):
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("DELETE FROM workout_videos WHERE id = ?", (video_id,))
    conn.commit()
    conn.close()
    return redirect('/admin_videos')


@app.route("/admin_store", methods=["GET", "POST"])
def admin_store():
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()
    conn.row_factory = sqlite3.Row

    # Safe upgrade for old DB
    try:
        conn.execute("ALTER TABLE products ADD COLUMN category TEXT DEFAULT 'General'")
        conn.execute("ALTER TABLE products ADD COLUMN description TEXT")
        conn.commit()
    except:
        pass

    # ---------------- ADD / DELETE PRODUCT ----------------
    if request.method == "POST":
        action = request.form.get("action")

        if action == "add":
            p_type = request.form.get("type")
            name = request.form.get("name")
            price = request.form.get("price")
            rating = request.form.get("rating")
            image_url = request.form.get("image_url")
            category = request.form.get("category", "General")
            description = request.form.get("description", "")

            conn.execute("""
                INSERT INTO products (type, name, price, rating, image_url, category, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (p_type, name, price, rating, image_url, category, description))
            conn.commit()
            flash("Product added successfully!")
            return redirect("/admin_store")

        elif action == "delete":
            product_id = request.form.get("product_id")
            conn.execute("DELETE FROM products WHERE id=?", (product_id,))
            conn.commit()
            flash("Product deleted successfully!")
            return redirect("/admin_store")

    # ---------------- FETCH PRODUCTS ----------------
    products = conn.execute("""
        SELECT * FROM products ORDER BY id DESC
    """).fetchall()

    # ---------------- FETCH ORDERS ----------------
    orders = conn.execute("""
        SELECT 
            o.id,
            o.date,
            o.status,
            p.name AS product_name,
            p.price,
            COALESCE(u.name, 'Unknown Member') AS member_name
        FROM product_orders o
        LEFT JOIN products p ON o.product_id = p.id
        LEFT JOIN users u ON o.member_id = u.id
        ORDER BY o.id DESC
    """).fetchall()

    # ---------------- STATS ----------------
    total_products = len(products)
    total_orders = len(orders)
    pending_orders = sum(1 for o in orders if str(o["status"]).lower() == "pending")
    store_revenue = sum(int(o["price"] or 0) for o in orders if str(o["status"]).lower() == "completed")

    conn.close()

    return render_template(
        "admin_store.html",
        products=products,
        orders=orders,
        total_products=total_products,
        total_orders=total_orders,
        pending_orders=pending_orders,
        store_revenue=store_revenue
    )

@app.route("/fulfill_order/<int:order_id>", methods=["POST"])
def fulfill_order(order_id):
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    conn = db()
    conn.execute("UPDATE product_orders SET status='Completed' WHERE id=?", (order_id,))
    conn.commit()
    conn.close()
    flash("Order fulfilled!", "success")
    return redirect("/admin_store")

@app.route("/admin_delete_product/<int:product_id>", methods=["POST"])
def admin_delete_product(product_id):
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    conn = db()
    conn.execute("DELETE FROM products WHERE id=?", (product_id,))
    conn.commit()
    conn.close()
    flash("Product removed!")
    return redirect("/admin_store")

@app.route("/admin")
def admin_redirect():
    return redirect("/admin_dashboard")


@app.route("/admin_members")
def admin_members():
    if session.get("role") != "admin":
        return redirect("/login")

    conn = db()

    members = conn.execute("""
        SELECT 
            m.*,
            p.id AS payment_id,
            p.status AS payment_status,
            p.approval_status
        FROM members m
        LEFT JOIN payments p ON p.member_id = (
            SELECT id FROM users WHERE users.name = m.name LIMIT 1
        )
        ORDER BY m.id DESC
    """).fetchall()

    conn.close()

    return render_template("admin_members.html", members=members)
    
@app.route("/admin_mark_left/<int:m_id>", methods=["POST"])
def admin_mark_left(m_id):
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    conn = db()
    member = conn.execute("SELECT name FROM members WHERE id=?", (m_id,)).fetchone()
    if member:
        conn.execute("UPDATE members SET payment_status='Left' WHERE id=?", (m_id,))
        conn.execute("UPDATE users SET role='left' WHERE name=?", (member["name"],))
    conn.commit()
    conn.close()
    return redirect("/admin_members")

@app.route("/admin_update_member", methods=["POST"])
def admin_update_member():
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    
    m_id = request.form.get("id")
    phone = request.form.get("phone")
    plan = request.form.get("plan")
    amount = request.form.get("amount")
    join_date = request.form.get("join_date")
    expiry_date = request.form.get("expiry_date")
    payment_status = request.form.get("payment_status")
    
    conn = db()
    conn.execute("""
        UPDATE members SET
        phone=?, plan=?, amount=?, join_date=?, expiry_date=?, payment_status=?
        WHERE id=?
    """, (phone, plan, amount, join_date, expiry_date, payment_status, m_id))
    conn.commit()
    conn.close()
    
    flash("Member details updated successfully!")
    return redirect("/admin_members")

@app.route('/admin_trainers', methods=['GET', 'POST'])
def admin_trainers():
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Ensure status column exists in old trainer tables
    try:
        cur.execute("ALTER TABLE trainers ADD COLUMN status TEXT DEFAULT 'Active'")
        conn.commit()
    except:
        pass

    cur.execute("""
        CREATE TABLE IF NOT EXISTS trainers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            phone TEXT,
            specialization TEXT,
            experience INTEGER,
            salary INTEGER,
            status TEXT
        )
    """)
    conn.commit()

    if request.method == 'POST':
        cur.execute("""
            INSERT INTO trainers (name, phone, specialization, experience, salary, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            request.form['name'],
            request.form['phone'],
            request.form['specialization'],
            request.form['experience'],
            request.form['salary'],
            request.form['status']
        ))
        conn.commit()
        return redirect('/admin_trainers')

    cur.execute("SELECT * FROM trainers ORDER BY id DESC")
    trainers = cur.fetchall()

    cur.execute("SELECT COUNT(*) FROM trainers")
    total_trainers = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM trainers WHERE status='Active'")
    active_trainers = cur.fetchone()[0]

    cur.execute("SELECT COALESCE(AVG(experience),0) FROM trainers")
    avg_experience = round(cur.fetchone()[0])

    cur.execute("SELECT COALESCE(SUM(salary),0) FROM trainers")
    total_salary = cur.fetchone()[0]

    conn.close()

    return render_template(
        'admin_trainers.html',
        trainers=trainers,
        total_trainers=total_trainers,
        active_trainers=active_trainers,
        avg_experience=avg_experience,
        total_salary=total_salary
    )

    @app.route("/trainer_profile/<int:trainer_id>")
    def trainer_profile(trainer_id):
        if "user" not in session or session.get("role") != "admin":
          return redirect("/login")

    conn = db()
    trainer = conn.execute("SELECT * FROM trainers WHERE id=?", (trainer_id,)).fetchone()
    conn.close()

    if not trainer:
        flash("Trainer not found", "error")
        return redirect("/trainers")

    return render_template("trainer_profile.html", trainer=trainer)

@app.route("/edit_trainer/<int:trainer_id>", methods=["GET", "POST"])
def edit_trainer(trainer_id):
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()

    if request.method == "POST":
        conn.execute("""
            UPDATE trainers
            SET name=?, phone=?, specialization=?, experience=?, salary=?, status=?
            WHERE id=?
        """, (
            request.form["name"],
            request.form["phone"],
            request.form["specialization"],
            request.form["experience"],
            request.form["salary"],
            request.form["status"],
            trainer_id
        ))
        conn.commit()
        conn.close()

        flash("Trainer updated successfully!", "success")
        return redirect("/admin_trainers")

    trainer = conn.execute("SELECT * FROM trainers WHERE id=?", (trainer_id,)).fetchone()
    conn.close()

    return render_template("edit_trainer.html", trainer=trainer)

@app.route("/delete_trainer/<int:trainer_id>")
def delete_trainer(trainer_id):
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()
    conn.execute("DELETE FROM trainers WHERE id=?", (trainer_id,))
    conn.commit()
    conn.close()

    flash("Trainer deleted successfully!", "success")
    return redirect("/admin_trainers")

@app.route("/admin_payments")
def admin_payments():
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()

    payments = conn.execute("""
        SELECT 
            p.id,
            COALESCE(u.name, m.name, 'Unknown Member') AS member_name,
            p.amount,
            p.date,
            p.status
        FROM payments p
        LEFT JOIN users u ON p.member_id = u.id
        LEFT JOIN members m ON p.member_id = m.id
        ORDER BY p.id DESC
    """).fetchall()

    total_transactions = len(payments)
    paid_count = sum(1 for p in payments if str(p["status"]).lower() == "paid")
    pending_count = sum(1 for p in payments if str(p["status"]).lower() == "pending")
    total_revenue = sum(float(p["amount"]) for p in payments if str(p["status"]).lower() == "paid")
    

    conn.close()

    return render_template(
        "admin_payments.html",
        payments=payments,
        total_transactions=total_transactions,
        paid_count=paid_count,
        pending_count=pending_count,
        total_revenue=total_revenue
    )

@app.route("/approve_payment/<int:payment_id>")
def approve_payment(payment_id):
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()
    payment = conn.execute(
        "SELECT * FROM payments WHERE id=?",
        (payment_id,)
    ).fetchone()

    if not payment:
        conn.close()
        flash("Payment not found", "error")
        return redirect("/admin_payments")

    from datetime import date, timedelta

    conn.execute("""
        UPDATE payments
        SET status='Paid', approval_status='Approved'
        WHERE id=?
    """, (payment_id,))

    user = conn.execute(
        "SELECT name, phone FROM users WHERE id=?",
        (payment["member_id"],)
    ).fetchone()

    existing = conn.execute(
        "SELECT id FROM members WHERE name=?",
        (user["name"],)
    ).fetchone()

    if existing:
        conn.execute("""
            UPDATE members
            SET renewal_status='Active',
                join_date=?,
                expiry_date=?,
                amount=?
            WHERE id=?
        """, (
            date.today().isoformat(),
            (date.today() + timedelta(days=30)).isoformat(),
            payment["amount"],
            existing["id"]
        ))
    else:
        conn.execute("""
            INSERT INTO members(name, phone, plan, amount, join_date, expiry_date, renewal_status)
            VALUES (?, ?, 'Basic', ?, ?, ?, 'Active')
        """, (
            user["name"],
            user["phone"],
            payment["amount"],
            date.today().isoformat(),
            (date.today() + timedelta(days=30)).isoformat()
        ))

    conn.commit()
    conn.close()

    flash("Payment approved and membership activated", "success")
    return redirect("/admin_payments")

@app.route('/admin_reports')
def admin_reports():
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # create logs table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS report_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            time TEXT NOT NULL
        )
    """)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM members")
    total_members = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM payments")
    total_payments = cur.fetchone()[0]

    cur.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='Paid'")
    revenue = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM report_logs")
    export_count = cur.fetchone()[0]

    cur.execute("SELECT name, time FROM report_logs ORDER BY id DESC LIMIT 8")
    report_logs = cur.fetchall()

    conn.close()

    return render_template(
        "admin_reports.html",
        total_members=total_members,
        total_payments=total_payments,
        revenue=revenue,
        export_count=export_count,
        report_logs=report_logs
    )

@app.route("/admin_send_report_sms", methods=["POST"])
def admin_send_report_sms():
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    
    phone = request.form.get("phone_number")
    report_type = request.form.get("report_type")
    
    conn = db()
    msg_body = ""
    
    if report_type == "summary":
        members_count = len(conn.execute("SELECT * FROM members").fetchall())
        payments = conn.execute("SELECT * FROM payments").fetchall()
        revenue = sum(p["amount"] for p in payments if p["amount"])
        msg_body = f"FIT_HUB Summary: {members_count} total members. Total Revenue: Rs.{revenue}."
    elif report_type == "financial":
        payments = conn.execute("SELECT * FROM payments").fetchall()
        pending = sum(1 for p in payments if p["status"]=="pending")
        msg_body = f"FIT_HUB Finance: {pending} pending payments. Please check dashboard."
    elif report_type == "members":
        members_count = len(conn.execute("SELECT * FROM members").fetchall())
        msg_body = f"FIT_HUB Members: We currently have {members_count} active members."
        
    conn.close()
    
    # ---------------------------------------------------------
    # Note: To send a real SMS, integrate Twilio or a similar service here.
    # from twilio.rest import Client
    # client = Client('ACCOUNT_SID', 'AUTH_TOKEN')
    # message = client.messages.create(body=msg_body, from_='+1234567890', to=phone)
    # ---------------------------------------------------------
    
    # Simulate sending by printing to console
    print(f"\n--- SIMULATED SMS TO {phone} ---")
    print(msg_body)
    print("---------------------------------\n")
    
    flash(f"Report '{report_type}' sent to {phone} successfully as an SMS!")
    return redirect("/admin_reports")

@app.route("/download_members_report")
def download_members_report():
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    conn = db()
    members = conn.execute("SELECT * FROM members").fetchall()
    conn.close()
    pdf_path = generate_members_report(members)
    return send_file(pdf_path, as_attachment=True)

@app.route("/download_payments_report")
def download_payments_report():
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    conn = db()
    payments = conn.execute("SELECT * FROM payments").fetchall()
    conn.close()
    pdf_path = generate_payments_report(payments)
    return send_file(pdf_path, as_attachment=True)

@app.route("/admin_notifications")
def admin_notifications():
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()
    conn.row_factory = sqlite3.Row
    alerts = []

    # ---------------- MEMBERSHIP ALERTS ----------------
    expired_members = conn.execute("""
        SELECT name, expiry_date
        FROM members
        WHERE expiry_date < date('now')
        ORDER BY expiry_date ASC
    """).fetchall()

    for m in expired_members:
        alerts.append({
            "type": "danger",
            "priority": "High",
            "icon": "fa-skull-crossbones",
            "title": "Membership Expired",
            "message": f"{m['name']}'s membership expired on {m['expiry_date']}.",
            "time": "Today",
            "member": m["name"],
            "action": "/members"
        })

        from datetime import datetime, timedelta



    # ---------------- PAYMENT ALERTS ----------------
    pending_payments = conn.execute("""
    SELECT 
        COALESCE(u.name, 'Unknown Member') AS member_name,
        p.amount,
        p.date
    FROM payments p
    LEFT JOIN users u ON p.member_id = u.id
    WHERE p.status='Pending'
    ORDER BY p.id DESC
""").fetchall()

    for p in pending_payments:
        alerts.append({
            "type": "warning",
            "priority": "Medium",
            "icon": "fa-file-invoice-dollar",
            "title": "Pending Payment",
            "message": f"{p['member_name']} has a pending payment of Rs.{p['amount']} for {p['date']}.",
            "time": "Today",
            "member": p["member_name"],
            "action": "/admin_payments"
        })

    # ---------------- STORE ALERTS ----------------
    low_stock = conn.execute("""
        SELECT name, type
        FROM products
        ORDER BY id ASC
        LIMIT 3
    """).fetchall()

    for s in low_stock:
        alerts.append({
            "type": "info",
            "priority": "Low",
            "icon": "fa-box-open",
            "title": "Store Alert",
            "message": f"{s['name']} in {s['type']} needs stock attention.",
            "time": "Now",
            "member": "Store",
            "action": "/admin_store"
        })

    # ---------------- TRAINER ALERTS ----------------
    inactive_trainers = conn.execute("""
        SELECT name
        FROM trainers
        WHERE status='Inactive'
    """).fetchall()

    for t in inactive_trainers:
        alerts.append({
            "type": "info",
            "priority": "Low",
            "icon": "fa-user-slash",
            "title": "Trainer Inactive",
            "message": f"{t['name']} is currently inactive.",
            "time": "Now",
            "member": t["name"],
            "action": "/admin_trainers"
        })

    # ---------------- REMOVE RESOLVED ----------------
    resolved = session.get("resolved_alerts", [])
    alerts = [a for i, a in enumerate(alerts) if i not in resolved]

    conn.close()
    return render_template("admin_notifications.html", alerts=alerts)

@app.route("/resolve_alert/<int:index>")
def resolve_alert(index):
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    resolved = session.get("resolved_alerts", [])

    if index not in resolved:
        resolved.append(index)

    session["resolved_alerts"] = resolved
    return redirect("/admin_notifications")

@app.route("/admin_approve_payment/<int:payment_id>", methods=["POST"])
def admin_approve_payment(payment_id):
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    conn = db()
    conn.execute("UPDATE payments SET status='Paid' WHERE id=?", (payment_id,))
    conn.commit()
    conn.close()
    flash("Payment marked as Paid.")
    return redirect("/admin_notifications")

@app.route("/admin_approve_trainer/<int:booking_id>", methods=["POST"])
def admin_approve_trainer(booking_id):
    if "user" not in session or session.get("role") != "admin": return redirect("/login")
    conn = db()
    conn.execute("UPDATE trainer_bookings SET status='Approved' WHERE id=?", (booking_id,))
    conn.commit()
    conn.close()
    flash("Trainer booking approved.")
    return redirect("/admin_notifications")

@app.route("/admin_settings", methods=["GET", "POST"])
def admin_settings():

    if "user" not in session:
        return redirect("/login")

    conn = db()

    if request.method == "POST":

        gym_name = request.form["gym_name"]
        monthly_fee = request.form["monthly_fee"]
        email = request.form["email"]
        phone = request.form["phone"]
        location = request.form["location"]
        announcement = request.form["announcement"]

        conn.execute("""
            UPDATE gym_settings
            SET gym_name=?, monthly_fee=?, email=?, phone=?, location=?, announcement=?
            WHERE id=1
        """, (
            gym_name,
            monthly_fee,
            email,
            phone,
            location,
            announcement
        ))

        conn.execute("""
            UPDATE users
            SET email=?
            WHERE id=?
        """, (
            email,
            session["user"]
        ))

        conn.commit()

    settings = conn.execute("""
        SELECT *
        FROM gym_settings
        WHERE id=1
    """).fetchone()

    admin = conn.execute("""
        SELECT *
        FROM users
        WHERE id=?
    """, (session["user"],)).fetchone()

    conn.close()

    return render_template(
        "admin_setting.html",
        settings=settings,
        admin=admin
    )


# ---------------- QR ----------------

@app.route("/qr")

def qr():

    img=qrcode.make("FIT_HUB_ENTRY")

    path="static/images/gym_qr.png"

    img.save(path)

    return send_file(

    path,

    mimetype="image/png"

    )


# ---------------- BILL ----------------

@app.route("/generate_bill")

def generate_bill():

    generate_invoice("Member",1000)

    return "Invoice Created"


# ---------------- TRAINER PROFILE ----------------

@app.route("/trainer_profile/<int:trainer_id>")
def trainer_profile(trainer_id):
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()
    trainer = conn.execute(
        "SELECT * FROM trainers WHERE id=?",
        (trainer_id,)
    ).fetchone()
    conn.close()

    if not trainer:
        flash("Trainer not found", "error")
        return redirect("/admin_trainers")

    return render_template("trainer_profile.html", trainer=trainer)

# ---------------- RUN ----------------
from datetime import datetime, timedelta
@app.route("/admin/approve_renewal/<int:payment_id>", methods=["POST"])
def approve_renewal(payment_id):
    if session.get("role") != "admin":
        return redirect("/login")

    conn = db()

    payment = conn.execute("SELECT * FROM payments WHERE id=?", (payment_id,)).fetchone()
    if not payment:
        conn.close()
        return redirect("/admin_members")

    expiry = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

    conn.execute("""
        UPDATE payments
        SET status='Paid', approval_status='Approved'
        WHERE id=?
    """, (payment_id,))

    conn.execute("""
        UPDATE members
        SET expiry_date=?, renewal_status='Approved'
        WHERE name = (SELECT name FROM users WHERE id=?)
    """, (expiry, payment["member_name"]))

    conn.commit()
    conn.close()

    flash("Membership renewed successfully.", "success")
    return redirect("/admin_members")



@app.route("/approve_member_payment/<int:payment_id>", methods=["POST"])
def approve_member_payment(payment_id):
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()

    payment = conn.execute(
        "SELECT * FROM payments WHERE id=?",
        (payment_id,)
    ).fetchone()

    if not payment:
        conn.close()
        flash("Payment not found", "error")
        return redirect("/admin_payments")

    expiry = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

    conn.execute("""
        UPDATE payments
        SET status='Paid', approval_status='Approved'
        WHERE id=?
    """, (payment_id,))

    conn.execute("""
        UPDATE members
        SET renewal_status='Active',
            expiry_date=?
        WHERE name = (SELECT name FROM users WHERE id=?)
    """, (expiry, payment["member_id"]))

    conn.commit()
    conn.close()

    flash("Payment approved successfully!", "success")
    return redirect("/admin_payments")

@app.route("/delete_payment/<int:payment_id>", methods=["POST"])
def delete_payment(payment_id):
    if "user" not in session or session.get("role") != "admin":
        return redirect("/login")

    conn = db()
    conn.execute("DELETE FROM payments WHERE id=?", (payment_id,))
    conn.commit()
    conn.close()

    flash("Payment deleted successfully", "success")
    return redirect("/admin_payments")

if __name__=="__main__":

    app.run(debug=True)