"""
Database models for the Color-Coded Emergency Response System.
Uses SQLite with Flask-SQLAlchemy for ORM.
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """
    System users. First registered user is the admin (is_admin=True).
    Only the admin can add more users via the admin page.
    """
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username} admin={self.is_admin}>"


class Alert(db.Model):
    """
    Stores emergency alerts received from IoT devices (ESP32/LoRa gateway).
    """
    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.String(64), nullable=False, index=True)
    emergency_type = db.Column(db.String(64), nullable=False)
    color = db.Column(db.String(32), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """Serialize alert for JSON API responses."""
        return {
            "id": self.id,
            "device_id": self.device_id,
            "emergency_type": self.emergency_type,
            "color": self.color,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<Alert {self.id} {self.emergency_type} from {self.device_id}>"
