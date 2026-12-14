
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, session, make_response
)

from flask_login import (
    login_user, logout_user, current_user, login_required
)

from extensions import db, limiter
from models import Admin, Vehicle, Driver

import pyotp
import qrcode
import io
import base64


auth_bp = Blueprint("auth", __name__)


# ADMIN LOGIN
@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        admin = Admin.query.filter_by(email=email).first()

        if (
            not admin
            or not admin.is_active
            or not admin.check_password(password)
        ):
            flash("Invalid email or password.", "error")
            return render_template("login.html"), 401

        session.clear()
        session["pending_admin_id"] = admin.id
        session.permanent = True

        return redirect(url_for("auth.setup_2fa"))

    return render_template("login.html")


# AUTHENTICATOR SETUP AND VERIFICATION
@auth_bp.route("/setup-2fa", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def setup_2fa():

    admin_id = session.get("pending_admin_id")

    if not admin_id:
        return redirect(url_for("auth.login"))

    admin = db.session.get(Admin, admin_id)

    if not admin or not admin.is_active:
        session.clear()
        return redirect(url_for("auth.login"))

    secret = admin.get_totp_secret()
    totp = pyotp.TOTP(secret)

    provisioning_uri = totp.provisioning_uri(
        name=admin.email,
        issuer_name="SAN TRAVELS"
    )

    qr_image = qrcode.make(provisioning_uri)

    image_buffer = io.BytesIO()
    qr_image.save(image_buffer, format="PNG")

    qr_base64 = base64.b64encode(
        image_buffer.getvalue()
    ).decode("utf-8")

    if request.method == "POST":

        code = request.form.get("code", "").strip()

        if len(code) == 6 and code.isdigit():

            if totp.verify(code, valid_window=1):

                if not admin.totp_enabled:
                    admin.totp_enabled = True
                    db.session.commit()

                session.clear()
                login_user(admin, remember=False, fresh=True)
                session.permanent = True

                return redirect(url_for("auth.dashboard"))

        flash("Invalid code. Please try again.", "error")

    response = make_response(
        render_template(
            "setup_2fa.html",
            qr_code=qr_base64
        )
    )

    response.headers["Cache-Control"] = (
        "no-store, no-cache, must-revalidate, private"
    )
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return response


# TWO-FACTOR VERIFICATION ROUTE
@auth_bp.route("/verify-2fa", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def verify_2fa():
    return redirect(url_for("auth.setup_2fa"))


# DASHBOARD
@auth_bp.route("/dashboard")
@login_required
def dashboard():

    total_vehicles = Vehicle.query.count()

    available_vehicles = Vehicle.query.filter_by(
        status="Available"
    ).count()

    total_drivers = Driver.query.count()

    available_drivers = Driver.query.filter_by(
        status="Available"
    ).count()

    recent_vehicles = (
        Vehicle.query
        .order_by(Vehicle.created_at.desc())
        .limit(5)
        .all()
    )

    recent_drivers = (
        Driver.query
        .order_by(Driver.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        total_vehicles=total_vehicles,
        available_vehicles=available_vehicles,
        total_drivers=total_drivers,
        available_drivers=available_drivers,
        recent_vehicles=recent_vehicles,
        recent_drivers=recent_drivers
    )


# ADMIN LOGOUT
@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()
    session.clear()

    flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))
