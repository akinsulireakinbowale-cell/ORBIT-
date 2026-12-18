
import os
from flask import Flask, render_template_string, request, redirect, session, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from markupsafe import escape

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "orbit-dev-key-change-before-production")

database_url = os.environ.get("DATABASE_URL", "sqlite:///orbit.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

class UserControl(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        unique=True,
        nullable=False
    )
    status = db.Column(db.String(20), default="active", nullable=False)
    note = db.Column(db.String(300), default="")

def admin_required():
    if "user_id" not in session:
        return redirect("/login")

    user = db.session.get(User, session["user_id"])
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()

    if not user or user.email.lower() != admin_email:
        return page("<h2>Access denied. Admin only.</h2>"), 403

    return None


def admin_required():
    if "user_id" not in session:
        return redirect("/login")

    user = db.session.get(User, session["user_id"])
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()

    if not user or user.email.lower() != admin_email:
        return page("<h2>Access denied. Admin only.</h2>"), 403

    return None

PLANS = [
    {"name": "Plan 1", "amount": 500},
    {"name": "Plan 2", "amount": 1000},
    {"name": "Plan 3", "amount": 1500},
    {"name": "Plan 4", "amount": 2200},
    {"name": "Plan 5", "amount": 3000},
    {"name": "Plan 6", "amount": 4000},
    {"name": "Plan 7", "amount": 5000},
    {"name": "Plan 8", "amount": 8000},
    {"name": "Plan 9", "amount": 10000}
]

STYLE = """
<style>
*{box-sizing:border-box}
body{margin:0;background:#101a30;color:white;font-family:Arial}
header{background:#172744;padding:22px;text-align:center;border-bottom:2px solid #d6ad48}
.logo{font-size:30px;font-weight:bold;color:#e6c56c}
nav{text-align:center;padding:18px}
a{color:#e6c56c;text-decoration:none;margin:10px}
main{max-width:900px;margin:35px auto;padding:20px}
.card{background:#1b2b48;padding:22px;margin:14px 0;border-radius:14px;border:1px solid #46536b}
h1,h2{color:#e6c56c}
input,button{padding:14px;margin:8px 0;width:100%;border-radius:8px;border:0}
button{background:#d6ad48;font-weight:bold;cursor:pointer}
.plan{display:inline-block;width:30%;min-width:180px;vertical-align:top}
.small{color:#c5cbd5;font-size:13px}
</style>
"""

def page(content):
    return render_template_string("""
    <!DOCTYPE html><html><head><meta name="viewport"
    content="width=device-width,initial-scale=1">
    <title>ORBIT Wealth Platform</title>
    """ + STYLE + """
    </head><body>
    <header><div class="logo">ORBIT</div>
    <div>WEALTH PLATFORM</div></header>
    <nav>
    <a href="/">Home</a>
    <a href="/plans">Plans</a>
    <a href="/dashboard">Dashboard</a>
    <a href="/admin">Admin Dashboard</a>
    <a href="/login">Login</a>
    <a href="/register">Register</a>
    <a href="/logout">Logout</a>
</nav>

@app.route("/")
def home():
    return page("""
    <div class="card">
    <h1>Welcome to ORBIT</h1>
    <h3>Your Financial Technology Experience</h3>
    <p>Explore our platform and manage your demo account.</p>
    <a href="/register"><button>GET STARTED</button></a>
    <p class="small">Demonstration platform. No real-money investments.</p>
    </div>
    <div class="card">
    <h2>Why ORBIT?</h2>
    <p>Simple account management, transparent information
    and a modern dashboard.</p>
    </div>
    """)

@app.route("/plans")
def plans():
    content = "<h1>Available Plans</h1><p>Illustrative plans only.</p>"

    for plan in PLANS:
        content += f"""
        <div class="card plan">
            <h2>{plan['name']}</h2>
            <h3>₦{plan['amount']:,}</h3>
            <p class="small">Demo plan — no payment enabled.</p>
        </div>
        """

    return page(content)

    return page(content)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not name or not email or len(password) < 8:
            return page("<h2>Enter valid details. Password must be at least 8 characters.</h2>")

        if User.query.filter_by(email=email).first():
            return page("<h2>Email already registered.</h2>")

        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()

        session["user_id"] = user.id
        return redirect("/dashboard")

    return page("""
    <div class="card">
    <h1>Create Account</h1>
    <form method="POST">
    <input name="name" placeholder="Full name" required>
    <input name="email" type="email" placeholder="Email address" required>
    <input name="password" type="password" placeholder="Password (8+ characters)" required minlength="8">
    <button type="submit">REGISTER</button>
    </form></div>
    """)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            control = UserControl.query.filter_by(
                user_id=user.id
            ).first()

            if control and control.status == "suspended":
                return page(
                    "<h2>Your account is currently suspended.</h2>"
                ), 403

            session.clear()
            session["user_id"] = user.id
            return redirect("/dashboard")

        return page("<h2>Incorrect email or password.</h2>"), 401

    return page("""
    <div class="card">
        <h1>Login</h1>
        <form method="POST">
            <input name="email" type="email"
                   placeholder="Email" required>
            <input name="password" type="password"
                   placeholder="Password" required>
            <button type="submit">LOGIN</button>
        </form>
    </div>
    """)
    

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    user = db.session.get(User, session["user_id"])

    if not user:
        session.clear()
        return redirect("/login")

    return page(f"""
    <div class="card">
        <h1>Welcome, {escape(user.name)}!</h1>
        <p>Email: {escape(user.email)}</p>
        <h2>Account Dashboard</h2>
        <p>Demo wallet balance: ₦0.00</p>
        <p>Investment records: No records yet.</p>
        <p class="small">
            No real deposits or withdrawals are available.
        </p>
    </div>
    """)
    

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")
    

@app.route("/admin")
def admin():
    access = admin_required()
    if access:
        return access

    users = User.query.order_by(User.id.desc()).all()
    total = User.query.count()

    active = 0
    suspended = 0
    rows = ""

    for user in users:
        control = UserControl.query.filter_by(
            user_id=user.id
        ).first()

        status = control.status if control else "active"

        if status == "active":
            active += 1
        else:
            suspended += 1

        rows += f"""
        <div class="card">
            <h3>{escape(user.name)}</h3>
            <p>{escape(user.email)}</p>
            <p>User ID: {user.id}</p>
            <p>Account status: {escape(status)}</p>

            <form method="POST"
                  action="/admin/user/{user.id}/status">
                <button name="status" value="active">
                    ACTIVATE
                </button>
                <button name="status" value="suspended">
                    SUSPEND
                </button>
            </form>
        </div>
        """

    notices = Announcement.query.order_by(
        Announcement.created_at.desc()
    ).limit(10).all()

    notice_html = ""
    for notice in notices:
        notice_html += f"""
        <div class="card">
            <h3>{escape(notice.title)}</h3>
            <p>{escape(notice.message)}</p>
        </div>
        """

    return page(f"""
    <h1>ORBIT ADMIN CONTROL CENTER</h1>

    <div class="card">
        <h2>1. PLATFORM STATISTICS</h2>
        <p>Total registered users: {total}</p>
        <p>Active users: {active}</p>
        <p>Suspended users: {suspended}</p>
    </div>

    <div class="card">
        <h2>2. USER MANAGEMENT</h2>
        <form method="GET" action="/admin/search">
            <input name="search"
                   placeholder="Search users by name or email">
            <button>SEARCH USERS</button>
        </form>
        {rows}
    </div>

    <div class="card">
        <h2>3. REFERRAL MANAGEMENT</h2>
        <form method="POST" action="/admin/referral">
            <input name="user_id" type="number"
                   placeholder="Enter user ID" required>
            <button>GENERATE REFERRAL CODE</button>
        </form>
        <a href="/admin/referrals">VIEW REFERRAL CODES</a>
    </div>

    <div class="card">
        <h2>4. PLATFORM NOTIFICATIONS</h2>
        <form method="POST" action="/admin/announcement">
            <input name="title"
                   placeholder="Announcement title" required>
            <textarea name="message"
                      placeholder="Write announcement"
                      required></textarea>
            <button>PUBLISH ANNOUNCEMENT</button>
        </form>
        <h3>Recent Announcements</h3>
        {notice_html}
    </div>

    <div class="card">
        <h2>5. DEMO TRANSACTION HISTORY</h2>
        <p>Demonstration records only.</p>
        <a href="/admin/transactions">VIEW TRANSACTIONS</a>
    </div>

    <div class="card">
        <h2>6. PLATFORM SETTINGS</h2>
        <form method="POST" action="/admin/settings">
            <input name="platform_name"
                   value="ORBIT WEALTH PLATFORM"
                   placeholder="Platform name">
            <input name="tagline"
                   placeholder="Platform tagline">
            <button>SAVE SETTINGS</button>
        </form>
    </div>
    """)
    
    
@app.route("/admin/user/<int:user_id>/status", methods=["POST"])
def admin_user_status(user_id):
    access = admin_required()
    if access:
        return access

    user = db.session.get(User, user_id)
    if not user:
        return "User not found", 404

    if user.email.lower() == os.environ.get("ADMIN_EMAIL", "").lower():
        return "You cannot suspend the main administrator.", 403

    status = request.form.get("status")
    if status not in ["active", "suspended"]:
        return "Invalid status", 400

    control = UserControl.query.filter_by(user_id=user_id).first()

    if not control:
        control = UserControl(user_id=user_id)
        db.session.add(control)

    control.status = status
    db.session.commit()
    return redirect("/admin")


@app.route("/admin/search")
def admin_search():
    access = admin_required()
    if access:
        return access

    term = request.args.get("search", "").strip()
    users = User.query.filter(
        db.or_(
            User.name.ilike(f"%{term}%"),
            User.email.ilike(f"%{term}%")
        )
    ).all()

    result = "<h1>Search Results</h1>"
    for user in users:
        result += f"""
        <div class="card">
            <h3>{escape(user.name)}</h3>
            <p>{escape(user.email)}</p>
            <p>User ID: {user.id}</p>
        </div>
        """

    result += '<a href="/admin">BACK TO ADMIN</a>'
    return page(result)


@app.route("/admin/referral", methods=["POST"])
def admin_create_referral():
    access = admin_required()
    if access:
        return access

    import secrets

    try:
        user_id = int(request.form.get("user_id", ""))
    except ValueError:
        return "Invalid user ID", 400

    user = db.session.get(User, user_id)
    if not user:
        return "User not found", 404

    existing = ReferralCode.query.filter_by(user_id=user_id).first()
    if existing:
        return "This user already has a referral code."

    code = secrets.token_hex(5).upper()
    db.session.add(ReferralCode(user_id=user_id, code=code))
    db.session.commit()

    return page(f"""
    <div class="card">
        <h2>Referral Code Created</h2>
        <h1>{escape(code)}</h1>
        <a href="/admin">BACK TO ADMIN</a>
    </div>
    """)


@app.route("/admin/referrals")
def admin_referrals():
    access = admin_required()
    if access:
        return access

    codes = ReferralCode.query.all()
    content = "<h1>Referral Codes</h1>"

    for item in codes:
        user = db.session.get(User, item.user_id)
        name = user.name if user else "Unknown user"
        content += f"""
        <div class="card">
            <p>User: {escape(name)}</p>
            <h3>{escape(item.code)}</h3>
        </div>
        """

    content += '<a href="/admin">BACK TO ADMIN</a>'
    return page(content)


@app.route("/admin/announcement", methods=["POST"])
def admin_announcement():
    access = admin_required()
    if access:
        return access

    title = request.form.get("title", "").strip()
    message = request.form.get("message", "").strip()

    if not title or not message:
        return "Title and message are required.", 400

    db.session.add(Announcement(title=title, message=message))
    db.session.commit()

    return redirect("/admin")


@app.route("/admin/transactions")
def admin_transactions():
    access = admin_required()
    if access:
        return access

    records = DemoTransaction.query.order_by(
        DemoTransaction.created_at.desc()
    ).all()

    content = """
    <h1>Demonstration Transaction Records</h1>
    <p>These records do not represent real payments or transfers.</p>
    """

    for item in records:
        user = db.session.get(User, item.user_id)
        name = user.name if user else "Unknown user"

        content += f"""
        <div class="card">
            <h3>{escape(name)}</h3>
            <p>{escape(item.description)}</p>
            <p>Demo amount: ₦{item.amount:,.2f}</p>
            <p>Status: {escape(item.status)}</p>
        </div>
        """

    content += '<a href="/admin">BACK TO ADMIN</a>'
    return page(content)


@app.route("/admin/settings", methods=["POST"])
def admin_settings():
    access = admin_required()
    if access:
        return access

    values = {
        "platform_name": request.form.get("platform_name", "").strip(),
        "tagline": request.form.get("tagline", "").strip()
    }

    for key, value in values.items():
        setting = PlatformSetting.query.filter_by(
            setting_key=key
        ).first()

        if setting:
            setting.setting_value = value
        else:
            db.session.add(
                PlatformSetting(
                    setting_key=key,
                    setting_value=value
                )
            )

    db.session.commit()
    return redirect("/admin")

@app.route("/health")
def health():
    return {"status": "online", "platform": "ORBIT"}

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
  
