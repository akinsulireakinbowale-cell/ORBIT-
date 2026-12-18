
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
    <a href="/login">Login</a>
    <a href="/register">Register</a>
    <a href="/logout">Logout</a>
    </nav>
    <main>""" + content + """</main></body></html>
    """)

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
            session.clear()
            session["user_id"] = user.id
            return redirect("/dashboard")

        return page("<h2>Incorrect email or password.</h2>")

    return page("""
    <div class="card">
    <h1>Login</h1>
    <form method="POST">
    <input name="email" type="email" placeholder="Email" required>
    <input name="password" type="password" placeholder="Password" required>
    <button>LOGIN</button>
    </form></div>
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
    <h1>Welcome, {user.name}!</h1>
    <p>Email: {user.email}</p>
    <h2>Account Dashboard</h2>
    <p>Demo wallet balance: ₦0.00</p>
    <p>Investment records: No records yet.</p>
    <p class="small">No real deposits or withdrawals are available.</p>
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

    search = request.args.get("search", "").strip()

    query = User.query
    if search:
        query = query.filter(
            db.or_(
                User.name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%")
            )
        )

    users = query.order_by(User.id.desc()).all()
    total_users = User.query.count()

    rows = ""
    for user in users:
        rows += f"""
        <div class="card">
            <h3>{escape(user.name)}</h3>
            <p>{escape(user.email)}</p>
            <p>User ID: {user.id}</p>
        </div>
        """

    return page(f"""
    <div class="card">
        <h1>ORBIT ADMIN DASHBOARD</h1>
        <h2>Total Registered Users: {total_users}</h2>

        <form method="GET">
            <input name="search"
                   placeholder="Search name or email"
                   value="{escape(search)}">
            <button type="submit">SEARCH USERS</button>
        </form>
    </div>
    {rows}
    """)

@app.route("/health")
def health():
    return {"status": "online", "platform": "ORBIT"}

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
  
