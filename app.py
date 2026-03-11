"""
Flask application for the IoT Color-Coded Emergency Response System.
Serves the dashboard and REST API for receiving alerts from ESP32/LoRa devices.
Includes login, one-time registration (first user = admin), and admin user management.
"""
import os
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, Alert, User

# Create Flask app
app = Flask(__name__)

# Configuration: SQLite database and secret key
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "database.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")

# Initialize database and Flask-Login
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to access the dashboard."


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Create tables on first run
with app.app_context():
    db.create_all()


# ---------------------------------------------------------------------------
# REST API: Receive alerts from IoT devices
# ---------------------------------------------------------------------------

@app.route("/api/alert", methods=["POST"])
def api_alert():
    """
    Accept emergency alert JSON from ESP32 or LoRa gateway.
    Expects: emergency_type, color, latitude, longitude, device_id, timestamp (optional).
    """
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400

    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid or empty JSON"}), 400

    # Required fields
    required = ["emergency_type", "color", "latitude", "longitude", "device_id"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400

    try:
        alert = Alert(
            device_id=str(data["device_id"]).strip(),
            emergency_type=str(data["emergency_type"]).strip().lower(),
            color=str(data["color"]).strip().lower(),
            latitude=float(data["latitude"]),
            longitude=float(data["longitude"]),
        )
        db.session.add(alert)
        db.session.commit()
        return jsonify({"success": True, "id": alert.id, "message": "Alert recorded"}), 201
    except (ValueError, TypeError) as e:
        db.session.rollback()
        return jsonify({"error": f"Invalid data: {str(e)}"}), 400


@app.route("/api/alerts", methods=["GET"])
def api_alerts():
    """
    Return latest alerts for dashboard and map (used by frontend polling).
    Optional query: limit (default 100), offset (default 0).
    """
    limit = min(int(request.args.get("limit", 100)), 500)
    offset = int(request.args.get("offset", 0))
    alerts = Alert.query.order_by(Alert.created_at.desc()).offset(offset).limit(limit).all()
    return jsonify({
        "alerts": [a.to_dict() for a in alerts],
        "total": Alert.query.count(),
    })


@app.route("/api/stats", methods=["GET"])
def api_stats():
    """Return aggregate stats for dashboard cards (total alerts, active count, device count)."""
    total = Alert.query.count()
    # "Active" = alerts in last 24 hours (configurable)
    from datetime import timedelta
    from sqlalchemy import func
    cutoff = datetime.utcnow() - timedelta(hours=24)
    active = Alert.query.filter(Alert.created_at >= cutoff).count()
    devices = db.session.query(Alert.device_id).distinct().count()
    return jsonify({
        "total_alerts": total,
        "active_emergencies": active,
        "devices_reporting": devices,
    })


# ---------------------------------------------------------------------------
# Auth: Login, Register (one-time), Logout, Admin
# ---------------------------------------------------------------------------

def registration_open():
    """Only the first user can register; after that the admin adds users."""
    return User.query.count() == 0


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log in with username and password."""
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if not username or not password:
            flash("Username and password are required.", "error")
            return render_template("login.html", registration_open=registration_open())
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            next_url = request.args.get("next") or url_for("index")
            return redirect(next_url)
        flash("Invalid username or password.", "error")
    return render_template("login.html", registration_open=registration_open())


@app.route("/register", methods=["GET", "POST"])
def register():
    """One-time registration: only allowed when no users exist. First user becomes admin."""
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if not registration_open():
        flash("Registration is closed. Only the admin can add new users.", "info")
        return redirect(url_for("login"))
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""
        if not username or len(username) < 2:
            flash("Username must be at least 2 characters.", "error")
            return render_template("register.html")
        if not password or len(password) < 4:
            flash("Password must be at least 4 characters.", "error")
            return render_template("register.html")
        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("register.html")
        if User.query.filter_by(username=username).first():
            flash("That username is already taken.", "error")
            return render_template("register.html")
        user = User(username=username, is_admin=True)  # First user is admin
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Account created. You are the administrator. You can now log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
@login_required
def logout():
    """Log out the current user."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/admin", methods=["GET", "POST"])
@login_required
def admin():
    """Admin only: add new users. List existing users."""
    if not current_user.is_admin:
        flash("Access denied. Admin only.", "error")
        return redirect(url_for("index"))
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if not username or len(username) < 2:
            flash("Username must be at least 2 characters.", "error")
            return redirect(url_for("admin"))
        if not password or len(password) < 4:
            flash("Password must be at least 4 characters.", "error")
            return redirect(url_for("admin"))
        if User.query.filter_by(username=username).first():
            flash(f"User '{username}' already exists.", "error")
            return redirect(url_for("admin"))
        user = User(username=username, is_admin=False)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f"User '{username}' has been added.", "success")
        return redirect(url_for("admin"))
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin.html", users=users)


# ---------------------------------------------------------------------------
# Web: Dashboard
# ---------------------------------------------------------------------------

@app.route("/")
@login_required
def index():
    """Serve the main dashboard page (login required)."""
    return render_template("dashboard.html")


# Run with: python app.py
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
