
import os
import secrets
from datetime import datetime, timezone

from flask import (
    Flask, request, redirect, url_for, session,
    flash, render_template_string, abort
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from werkzeug.security import generate_password_hash, check_password_hash
from markupsafe import escape


# --------------------------------
# APP CONFIGURATION
# --------------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "local-development-key-change-me")

database_url = os.environ.get("DATABASE_URL", "sqlite:///orbit.db")

if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}

db = SQLAlchemy(app)

ADMIN_EMAIL = os.environ.get(
    "ADMIN_EMAIL",
    "williamharrisonjm876@gmail.com"
).strip().lower()


# --------------------------------
# DATABASE MODELS
# --------------------------------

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


class ReferralCode(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        unique=True,
        nullable=False
    )
    code = db.Column(db.String(30), unique=True, nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


class DemoTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), default="Demo record")
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


class PlatformSetting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    setting_key = db.Column(db.String(100), unique=True, nullable=False)
    setting_value = db.Column(db.String(300), nullable=False)


# --------------------------------
# PAGE DESIGN
# --------------------------------

STYLE = """
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    background: #f3f6fb;
    color: #172033;
    font-family: Arial, sans-serif;
}
nav {
    background: #102b55;
    padding: 16px;
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
}
nav a {
    color: white;
    text-decoration: none;
    font-weight: bold;
}
.container {
    width: 94%;
    max-width: 1100px;
    margin: 25px auto;
}
.card {
    background: white;
    padding: 20px;
    border-radius: 12px;
    margin-bottom: 18px;
    box-shadow: 0 2px 9px #00000010;
}
h1, h2, h3 { color: #174ea6; }
input, textarea, select {
    width: 100%;
    padding: 12px;
    margin: 7px 0 14px;
    border: 1px solid #ccd3df;
    border-radius: 7px;
}
button, .btn {
    display: inline-block;
    background: #174ea6;
    color: white;
    padding: 11px 16px;
    border: 0;
    border-radius: 7px;
    text-decoration: none;
    cursor: pointer;
}
.danger { background: #b42318; }
.success { color: #16803c; }
.muted { color: #687386; }
.stat {
    background: #eaf1ff;
    padding: 16px;
    border-radius: 9px;
}
.grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 14px;
}
table {
    width: 100%;
    border-collapse: collapse;
    background: white;
}
th, td {
    padding: 11px;
    text-align: left;
    border-bottom: 1px solid #e5e8ef;
}
.table-wrap { overflow-x: auto; }
.alert {
    padding: 12px;
    background: #fff3cd;
    border-radius: 7px;
    margin-bottom: 12px;
}
footer {
    text-align: center;
    padding: 25px;
    color: #687386;
}
</style>
"""

BASE = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>ORBIT WEALTH PLATFORM</title>
    {{ style|safe }}
</head>
<body>
<nav>
    <a href="{{ url_for('home') }}">ORBIT</a>
    <a href="{{ url_for('plans') }}">Plans</a>
    {% if session.get('user_id') %}
        <a href="{{ url_for('dashboard') }}">Dashboard</a>
        {% if session.get('is_admin') %}
            <a href="{{ url_for('admin_dashboard') }}">Admin Dashboard</a>
        {% endif %}
        <a href="{{ url_for('logout') }}">Logout</a>
    {% else %}
        <a href="{{ url_for('login') }}">Login</a>
        <a href="{{ url_for('register') }}">Register</a>
    {% endif %}
</nav>

<div class="container">
    {% with messages = get_flashed_messages() %}
        {% for message in messages %}
            <div class="alert">{{ message }}</div>
        {% endfor %}
    {% endwith %}
    {{ content|safe }}
</div>

<footer>ORBIT WEALTH PLATFORM · Demonstration platform only</footer>
</body>
</html>
"""


def page(content, **context):
    rendered_content = render_template_string(content, **context)
    return render_template_string(
        BASE,
        content=rendered_content,
        style=STYLE
    )


# --------------------------------
# LOGIN AND ADMIN HELPERS
# --------------------------------

def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


def admin_required():
    user = current_user()

    if not user:
        flash("Please log in first.")
        return redirect(url_for("login"))

    if user.email.lower() != ADMIN_EMAIL:
        abort(403)

    return None


def create_referral_code(user_id):
    existing = ReferralCode.query.filter_by(user_id=user_id).first()

    if existing:
        return existing

    code = secrets.token_hex(4).upper()

    while ReferralCode.query.filter_by(code=code).first():
        code = secrets.token_hex(4).upper()

    referral = ReferralCode(user_id=user_id, code=code)
    db.session.add(referral)
    db.session.commit()

    return referral


# --------------------------------
# HOME AND PLANS
# --------------------------------

@app.route("/")
def home():
    return page("""
    <div class="card">
        <h1>Welcome to ORBIT</h1>
        <h3>Your journey starts here.</h3>
        <p>Explore the ORBIT platform and manage your demonstration account.</p>
        <a class="btn" href="{{ url_for('register') }}">Get Started</a>
        <a class="btn" href="{{ url_for('plans') }}">View Plans</a>
    </div>

    <div class="card">
        <h2>Why ORBIT?</h2>
        <p>A simple platform demonstration with account management,
        announcements and referral-code features.</p>
        <p class="muted">All displayed financial information is for demonstration
        purposes only. No real-money transactions are available.</p>
    </div>
    """)


@app.route("/plans")
def plans():
    return page("""
    <h1>Available Plans</h1>
    <div class="grid">
        <div class="card">
            <h2>Starter</h2>
            <p>Account demonstration</p>
            <h3>Demo plan</h3>
        </div>
        <div class="card">
            <h2>Standard</h2>
            <p>Platform feature demonstration</p>
            <h3>Demo plan</h3>
        </div>
        <div class="card">
            <h2>Premium</h2>
            <p>Advanced feature demonstration</p>
            <h3>Demo plan</h3>
        </div>
    </div>
    <p class="muted">These are informational demonstrations, not investment
    offers or payment plans.</p>
    """)


# --------------------------------
# REGISTRATION
# --------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please complete all fields.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("This email is already registered.")
            return redirect(url_for("register"))

        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(user)
        db.session.commit()

        create_referral_code(user.id)

        flash("Registration successful. Please log in.")
        return redirect(url_for("login"))

    return page("""
    <div class="card">
        <h1>Create Account</h1>
        <form method="POST">
            <label>Full name</label>
            <input name="name" required>

            <label>Email address</label>
            <input type="email" name="email" required>

            <label>Password</label>
            <input type="password" name="password" minlength="8" required>

            <button type="submit">Register</button>
        </form>
    </div>
    """)


# --------------------------------
# LOGIN AND LOGOUT
# --------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password, password):
            flash("Incorrect email or password.")
            return redirect(url_for("login"))

        control = UserControl.query.filter_by(user_id=user.id).first()

        if control and control.status != "active":
            flash("This account is currently suspended.")
            return redirect(url_for("login"))

        session.clear()
        session["user_id"] = user.id
        session["is_admin"] = user.email.lower() == ADMIN_EMAIL

        flash("Welcome back.")
        return redirect(url_for("dashboard"))

    return page("""
    <div class="card">
        <h1>Login</h1>
        <form method="POST">
            <label>Email address</label>
            <input type="email" name="email" required>

            <label>Password</label>
            <input type="password" name="password" required>

            <button type="submit">Login</button>
        </form>
    </div>
    """)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.")
    return redirect(url_for("home"))


# --------------------------------
# USER DASHBOARD
# --------------------------------

@app.route("/dashboard")
def dashboard():
    user = current_user()

    if not user:
        return redirect(url_for("login"))

    referral = create_referral_code(user.id)

    announcements = Announcement.query.order_by(
        Announcement.id.desc()
    ).limit(10).all()

    transactions = DemoTransaction.query.filter_by(
        user_id=user.id
    ).order_by(DemoTransaction.id.desc()).limit(10).all()

    return page("""
    <div class="card">
        <h1>Welcome, {{ user.name }}</h1>
        <p>Email: {{ user.email }}</p>
        <p>Account status: <strong>Active</strong></p>
    </div>

    <div class="card">
        <h2>Your Referral Code</h2>
        <h3>{{ referral.code }}</h3>
        <p class="muted">This code is for demonstration purposes.</p>
    </div>

    <div class="card">
        <h2>Announcements</h2>
        {% for item in announcements %}
            <div>
                <h3>{{ item.title }}</h3>
                <p>{{ item.message }}</p>
                <hr>
            </div>
        {% else %}
            <p>No announcements yet.</p>
        {% endfor %}
    </div>

    <div class="card">
        <h2>Demo Records</h2>
        {% for item in transactions %}
            <p>{{ item.description }} — {{ "%.2f"|format(item.amount) }}
            <span class="muted">({{ item.status }})</span></p>
        {% else %}
            <p>No demo records available.</p>
        {% endfor %}
    </div>
    """, user=user, referral=referral,
       announcements=announcements, transactions=transactions)


# --------------------------------
# ADMIN DASHBOARD
# --------------------------------

@app.route("/admin")
def admin_dashboard():
    access = admin_required()
    if access:
        return access

    users = User.query.order_by(User.id.desc()).all()
    announcements = Announcement.query.order_by(
        Announcement.id.desc()
    ).limit(5).all()

    total_users = User.query.count()
    total_referrals = ReferralCode.query.count()
    total_announcements = Announcement.query.count()
    total_demo_records = DemoTransaction.query.count()

    search = request.args.get("q", "").strip()

    if search:
        users = User.query.filter(
            or_(
                User.name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%")
            )
        ).order_by(User.id.desc()).all()

    return page("""
    <h1>ORBIT Admin Dashboard</h1>

    <div class="grid">
        <div class="stat">
            <h3>{{ total_users }}</h3>
            <p>Total Users</p>
        </div>
        <div class="stat">
            <h3>{{ total_referrals }}</h3>
            <p>Referral Codes</p>
        </div>
        <div class="stat">
            <h3>{{ total_announcements }}</h3>
            <p>Announcements</p>
        </div>
        <div class="stat">
            <h3>{{ total_demo_records }}</h3>
            <p>Demo Records</p>
        </div>
    </div>

    <div class="card">
        <h2>User Management</h2>
        <form method="GET">
            <input name="q" placeholder="Search name or email"
                   value="{{ search }}">
            <button type="submit">Search</button>
        </form>

        <div class="table-wrap">
        <table>
            <tr>
                <th>ID</th><th>Name</th><th>Email</th><th>Status</th>
                <th>Action</th>
            </tr>
            {% for user in users %}
            <tr>
                <td>{{ user.id }}</td>
                <td>{{ user.name }}</td>
                <td>{{ user.email }}</td>
                <td>
                    {% set control = controls.get(user.id) %}
                    {{ control.status if control else "active" }}
                </td>
                <td>
                    {% if user.email.lower() != admin_email %}
                    <form method="POST"
                          action="{{ url_for('change_user_status', user_id=user.id) }}">
                        <button type="submit" name="status"
                                value="{{ 'active' if controls.get(user.id) and controls.get(user.id).status != 'active' else 'suspended' }}">
                            {{ 'Activate' if controls.get(user.id) and controls.get(user.id).status != 'active' else 'Suspend' }}
                        </button>
                    </form>
                    {% else %}
                    Admin
                    {% endif %}
                </td>
            </tr>
            {% else %}
            <tr><td colspan="5">No users found.</td></tr>
            {% endfor %}
        </table>
        </div>
    </div>

    <div class="card">
        <h2>Create Referral Code</h2>
        <form method="POST" action="{{ url_for('admin_create_referral') }}">
            <label>Select user</label>
            <select name="user_id" required>
                {% for user in all_users %}
                    <option value="{{ user.id }}">
                        {{ user.name }} — {{ user.email }}
                    </option>
                {% endfor %}
            </select>
            <button type="submit">Create Code</button>
        </form>
        <p><a href="{{ url_for('admin_referrals') }}">View referral codes</a></p>
    </div>

    <div class="card">
        <h2>Publish Announcement</h2>
        <form method="POST" action="{{ url_for('admin_announcement') }}">
            <input name="title" placeholder="Announcement title" required>
            <textarea name="message" placeholder="Write announcement"
                      required></textarea>
            <button type="submit">Publish</button>
        </form>
    </div>

    <div class="card">
        <h2>Demo Records</h2>
        <p><a href="{{ url_for('admin_transactions') }}">View demo records</a></p>
    </div>

    <div class="card">
        <h2>Platform Settings</h2>
        <p><a href="{{ url_for('admin_settings') }}">Manage settings</a></p>
    </div>

    <div class="card">
        <h2>Recent Announcements</h2>
        {% for item in announcements %}
            <p><strong>{{ item.title }}</strong> — {{ item.message }}</p>
        {% else %}
            <p>No announcements yet.</p>
        {% endfor %}
    </div>
    """,
    users=users,
    all_users=User.query.order_by(User.name).all(),
    controls={
        item.user_id: item
        for item in UserControl.query.all()
    },
    total_users=total_users,
    total_referrals=total_referrals,
    total_announcements=total_announcements,
    total_demo_records=total_demo_records,
    announcements=announcements,
    search=search,
    admin_email=ADMIN_EMAIL
    )


# --------------------------------
# ADMIN: USER STATUS
# --------------------------------

@app.route("/admin/user/<int:user_id>/status", methods=["POST"])
def change_user_status(user_id):
    access = admin_required()
    if access:
        return access

    user = db.session.get(User, user_id)

    if not user:
        flash("User not found.")
        return redirect(url_for("admin_dashboard"))

    if user.email.lower() == ADMIN_EMAIL:
        flash("The administrator account cannot be suspended.")
        return redirect(url_for("admin_dashboard"))

    status = request.form.get("status")

    if status not in ["active", "suspended"]:
        flash("Invalid account status.")
        return redirect(url_for("admin_dashboard"))

    control = UserControl.query.filter_by(user_id=user.id).first()

    if not control:
        control = UserControl(user_id=user.id)
        db.session.add(control)

    control.status = status
    db.session.commit()

    flash("User status updated.")
    return redirect(url_for("admin_dashboard"))


# --------------------------------
# ADMIN: REFERRALS
# --------------------------------

@app.route("/admin/referral", methods=["POST"])
def admin_create_referral():
    access = admin_required()
    if access:
        return access

    user_id = request.form.get("user_id", type=int)
    user = db.session.get(User, user_id) if user_id else None

    if not user:
        flash("Please select a valid user.")
        return redirect(url_for("admin_dashboard"))

    create_referral_code(user.id)
    flash("Referral code is ready.")
    return redirect(url_for("admin_referrals"))


@app.route("/admin/referrals")
def admin_referrals():
    access = admin_required()
    if access:
        return access

    referrals = ReferralCode.query.order_by(
        ReferralCode.id.desc()
    )
    return page("""
    <div class="card">
        <h1>Referral Codes</h1>
        <div class="table-wrap">
        <table>
            <tr><th>User</th><th>Email</th><th>Code</th></tr>
            {% for item in referrals %}
                {% set user = users.get(item.user_id) %}
                <tr>
                    <td>{{ user.name if user else "Unknown user" }}</td>
                    <td>{{ user.email if user else "Unavailable" }}</td>
                    <td>{{ item.code }}</td>
                </tr>
            {% else %}
                <tr><td colspan="3">No referral codes found.</td></tr>
            {% endfor %}
        </table>
        </div>
        <p><a href="{{ url_for('admin_dashboard') }}">Back to dashboard</a></p>
    </div>
    """, referrals=referrals,
       users={u.id: u for u in User.query.all()})

# --------------------------------
# ADMIN: ANNOUNCEMENTS
# --------------------------------

@app.route("/admin/announcement", methods=["POST"])
def admin_announcement():
    access = admin_required()
    if access:
        return access

    title = request.form.get("title", "").strip()
    message = request.form.get("message", "").strip()

    if not title or not message:
        flash("Both announcement fields are required.")
        return redirect(url_for("admin_dashboard"))

    announcement = Announcement(title=title, message=message)
    db.session.add(announcement)
    db.session.commit()

    flash("Announcement published.")
    return redirect(url_for("admin_dashboard"))


# --------------------------------
# ADMIN: DEMO RECORDS
# --------------------------------
@app.route("/admin/transactions", methods=["GET", "POST"])
def admin_transactions():
    access = admin_required()
    if access:
        return access

    if request.method == "POST":
        user_id = request.form.get("user_id", type=int)
        description = request.form.get("description", "").strip()
        amount = request.form.get("amount", type=float)

        user = db.session.get(User, user_id) if user_id else None

        if not user or not description or amount is None or amount < 0:
            flash("Enter valid demo record details.")
            return redirect(url_for("admin_transactions"))

        record = DemoTransaction(
            user_id=user.id,
            description=description,
            amount=amount,
            status="Demo record only"
        )

        db.session.add(record)
        db.session.commit()

                flash("Demo record created.")
        return redirect(url_for("admin_transactions"))

    records = DemoTransaction.query.order_by(
        DemoTransaction.id.desc()
    ).all()

    return page("""
    <div class="card">
        <h1>Demo Records</h1>
        <p class="muted">These records do not represent real deposits,
        withdrawals, payments or investment transactions.</p>

        <form method="POST">
            <label>User</label>
            <select name="user_id" required>
                {% for user in users %}
                    <option value="{{ user.id }}">
                        {{ user.name }} — {{ user.email }}
                    </option>
                {% endfor %}
            </select>

            <label>Description</label>
            <input name="description" required> <label>Demo amount</label>
            <input type="number" name="amount" min="0"
                   step="0.01" required>

            <button type="submit">Add Demo Record</button>
        </form>
    </div>

    <div class="card">
        <h2>All Demo Records</h2>
        <div class="table-wrap">
        <table>
            <tr><th>User</th><th>Description</th><th>Amount</th><th>Status</th></tr>
            {% for record in records %}
                {% set user = user_map.get(record.user_id) %}
                <tr>
                    <td>{{ user.name if user else "Unknown" }}</td>
                    <td>{{ record.description }}</td>
                    <td>{{ "%.2f"|format(record.amount) }}</td>
                    <td>{{ record.status }}</td>
                </tr>
            {% else %}
                <tr><td colspan="4">No records available.</td></tr>
            {% endfor %}
        </table>
        </div>
        <p><a href="{{ url_for('admin_dashboard') }}">Back to dashboard</a></p>
      </div>
    """,
    users=User.query.order_by(User.name).all(),
    records=records,
    user_map={u.id: u for u in User.query.all()}
    )


# --------------------------------
# ADMIN: PLATFORM SETTINGS
# --------------------------------

@app.route("/admin/settings", methods=["GET", "POST"])
def admin_settings():
    access = admin_required()
    if access:
        return access

    if request.method == "POST":
        key = request.form.get("setting_key", "").strip()
        value = request.form.get("setting_value", "").strip()

        if not key or not value:
            flash("Complete both settings fields.")return redirect(url_for("admin_settings"))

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
        flash("Platform setting saved.")
        return redirect(url_for("admin_settings"))

    settings = PlatformSetting.query.order_by(
        PlatformSetting.setting_key
    ).all()

    return page("""
    <div class="card">
        <h1>Platform Settings</h1>

        <form method="POST">
            <label>Setting name</label>
            <input name="setting_key" required>

            <label>Setting value</label>
            <input name="setting_value" required><button type="submit">Save Setting</button>
        </form>
    </div>

    <div class="card">
        <h2>Saved Settings</h2>
        {% for setting in settings %}
            <p><strong>{{ setting.setting_key }}</strong>:
               {{ setting.setting_value }}</p>
        {% else %}
            <p>No settings saved.</p>
        {% endfor %}
        <p><a href="{{ url_for('admin_dashboard') }}">Back to dashboard</a></p>
    </div>
    """, settings=settings)


# --------------------------------
# HEALTH CHECK
# --------------------------------

@app.route("/health")
def health():
    try:
        db.session.execute(db.text("SELECT 1"))
        return {
            "status": "online",
            "database": "connected",
            "platform": "ORBIT"
        }, 200
    except Exception:
        db.session.rollback()
        return {
            "status": "error",
            "database": "disconnected"
        }, 503


# --------------------------------
# CREATE DATABASE TABLES
# --------------------------------

with app.app_context():
    db.create_all()


# --------------------------------
# START APPLICATION
# --------------------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
    
