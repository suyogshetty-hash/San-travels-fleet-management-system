
from flask_login import UserMixin
from cryptography.fernet import Fernet
from flask import current_app
from datetime import datetime

from extensions import db, bcrypt


class Admin(UserMixin, db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    totp_secret = db.Column(db.String(255), nullable=False)
    totp_enabled = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

    def check_password(self, password):
        return bcrypt.check_password_hash(
            self.password_hash, password
        )

    def set_totp_secret(self, secret):
        encryption_key = current_app.config["TOTP_ENCRYPTION_KEY"]
        cipher = Fernet(encryption_key.encode())
        self.totp_secret = cipher.encrypt(secret.encode()).decode()

    def get_totp_secret(self):
        encryption_key = current_app.config["TOTP_ENCRYPTION_KEY"]
        cipher = Fernet(encryption_key.encode())
        return cipher.decrypt(self.totp_secret.encode()).decode()


class Vehicle(db.Model):
    __tablename__ = "vehicles"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_number = db.Column(
        db.String(30), unique=True, nullable=False, index=True
    )
    vehicle_type = db.Column(db.String(50), nullable=False)
    make_model = db.Column(db.String(100), nullable=False)
    seating_capacity = db.Column(db.Integer, nullable=False)
    fuel_type = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Available")
    registration_expiry = db.Column(db.Date)
    insurance_expiry = db.Column(db.Date)
    notes = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow, nullable=False
    )

    drivers = db.relationship("Driver", back_populates="vehicle")
    tripsheets = db.relationship("TripSheet", back_populates="vehicle")
    expenses = db.relationship("Expense", back_populates="vehicle")

    def __repr__(self):
        return f"<Vehicle {self.vehicle_number}>"


class Driver(db.Model):
    __tablename__ = "drivers"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    licence_number = db.Column(
        db.String(50), unique=True, nullable=False, index=True
    )
    licence_expiry = db.Column(db.Date)
    address = db.Column(db.Text)
    status = db.Column(db.String(30), nullable=False, default="Available")

    vehicle_id = db.Column(
        db.Integer, db.ForeignKey("vehicles.id"), nullable=True
    )

    vehicle = db.relationship("Vehicle", back_populates="drivers")
    tripsheets = db.relationship("TripSheet", back_populates="driver")

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow, nullable=False
    )

    def __repr__(self):
        return f"<Driver {self.full_name}>"


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)

    customer_type = db.Column(
        db.String(30), nullable=False, default="Individual"
    )

    full_name = db.Column(db.String(120), nullable=False, index=True)
    company_name = db.Column(db.String(150))
    phone_number = db.Column(db.String(20), nullable=False, index=True)
    email = db.Column(db.String(120))
    gst_number = db.Column(db.String(20))
    address = db.Column(db.Text)
    notes = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow, nullable=False
    )

    payments = db.relationship("Payment", back_populates="customer")
    tripsheets = db.relationship("TripSheet", back_populates="customer")

    def __repr__(self):
        return f"<Customer {self.full_name}>"


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=False
    )

    amount = db.Column(db.Numeric(12, 2), nullable=False)

    payment_date = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    payment_method = db.Column(db.String(40), nullable=False)
    transaction_reference = db.Column(db.String(120))

    status = db.Column(
        db.String(30),
        nullable=False,
        default="Received"
    )

    notes = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    customer = db.relationship("Customer", back_populates="payments")

    def __repr__(self):
        return f"<Payment {self.id}: {self.amount}>"


class TripSheet(db.Model):
    __tablename__ = "tripsheets"

    id = db.Column(db.Integer, primary_key=True)

    vehicle_id = db.Column(
        db.Integer,
        db.ForeignKey("vehicles.id"),
        nullable=False
    )

    driver_id = db.Column(
        db.Integer,
        db.ForeignKey("drivers.id"),
        nullable=False
    )

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=False
    )

    trip_date = db.Column(db.Date, nullable=False)

    starting_location = db.Column(db.String(200), nullable=False)
    ending_location = db.Column(db.String(200), nullable=False)

    start_odometer = db.Column(db.Numeric(10, 2), nullable=False)
    end_odometer = db.Column(db.Numeric(10, 2))

    status = db.Column(
        db.String(30),
        nullable=False,
        default="Planned"
    )

    notes = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    vehicle = db.relationship("Vehicle", back_populates="tripsheets")
    driver = db.relationship("Driver", back_populates="tripsheets")
    customer = db.relationship("Customer", back_populates="tripsheets")

    @property
    def distance_km(self):
        if self.end_odometer is None:
            return None

        return self.end_odometer - self.start_odometer

    def __repr__(self):
        return f"<TripSheet {self.id}>"


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)

    vehicle_id = db.Column(
        db.Integer,
        db.ForeignKey("vehicles.id"),
        nullable=True
    )

    expense_date = db.Column(db.Date, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)

    payment_method = db.Column(db.String(40), nullable=False)
    vendor = db.Column(db.String(120))
    reference_number = db.Column(db.String(120))
    notes = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    vehicle = db.relationship("Vehicle", back_populates="expenses")

    def __repr__(self):
        return f"<Expense {self.id}: {self.amount}>"
