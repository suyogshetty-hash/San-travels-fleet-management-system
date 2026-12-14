
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash
)
from flask_login import login_required
from sqlalchemy.exc import IntegrityError
from datetime import datetime

from extensions import db
from models import Vehicle

vehicles_bp = Blueprint("vehicles", __name__, url_prefix="/vehicles")


@vehicles_bp.route("/")
@login_required
def index():

    search = request.args.get("search", "").strip()

    query = Vehicle.query

    if search:
        query = query.filter(
            Vehicle.vehicle_number.ilike(f"%{search}%")
        )

    vehicles = query.order_by(Vehicle.id.desc()).all()

    return render_template(
        "vehicles.html",
        vehicles=vehicles,
        search=search
    )


@vehicles_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():

    if request.method == "POST":

        vehicle_number = request.form.get(
            "vehicle_number", ""
        ).strip().upper()

        vehicle_type = request.form.get(
            "vehicle_type", ""
        ).strip()

        make_model = request.form.get(
            "make_model", ""
        ).strip()

        fuel_type = request.form.get(
            "fuel_type", ""
        ).strip()

        status = request.form.get(
            "status", "Available"
        ).strip()

        try:
            seating_capacity = int(
                request.form.get("seating_capacity", "")
            )

            if seating_capacity < 1:
                raise ValueError

        except ValueError:
            flash("Enter a valid seating capacity.", "error")
            return render_template("vehicle_form.html", vehicle=None)

        if not all([
            vehicle_number,
            vehicle_type,
            make_model,
            fuel_type
        ]):
            flash("Please fill in all required fields.", "error")
            return render_template("vehicle_form.html", vehicle=None)

        vehicle = Vehicle(
            vehicle_number=vehicle_number,
            vehicle_type=vehicle_type,
            make_model=make_model,
            seating_capacity=seating_capacity,
            fuel_type=fuel_type,
            status=status,
            registration_expiry=parse_date(
                request.form.get("registration_expiry")
            ),
            insurance_expiry=parse_date(
                request.form.get("insurance_expiry")
            ),
            notes=request.form.get("notes", "").strip()
        )

        try:
            db.session.add(vehicle)
            db.session.commit()
            flash("Vehicle added successfully.", "success")
            return redirect(url_for("vehicles.index"))

        except IntegrityError:
            db.session.rollback()
            flash("This vehicle number already exists.", "error")

    return render_template("vehicle_form.html", vehicle=None)


@vehicles_bp.route("/edit/<int:vehicle_id>", methods=["GET", "POST"])
@login_required
def edit(vehicle_id):

    vehicle = db.get_or_404(Vehicle, vehicle_id)

    if request.method == "POST":

        vehicle_number = request.form.get(
            "vehicle_number", ""
        ).strip().upper()

        vehicle_type = request.form.get(
            "vehicle_type", ""
        ).strip()

        make_model = request.form.get(
            "make_model", ""
        ).strip()

        fuel_type = request.form.get(
            "fuel_type", ""
        ).strip()

        try:
            seating_capacity = int(
                request.form.get("seating_capacity", "")
            )

            if seating_capacity < 1:
                raise ValueError

        except ValueError:
            flash("Enter a valid seating capacity.", "error")
            return render_template("vehicle_form.html", vehicle=vehicle)

        if not all([
            vehicle_number,
            vehicle_type,
            make_model,
            fuel_type
        ]):
            flash("Please fill in all required fields.", "error")
            return render_template("vehicle_form.html", vehicle=vehicle)

        vehicle.vehicle_number = vehicle_number
        vehicle.vehicle_type = vehicle_type
        vehicle.make_model = make_model
        vehicle.seating_capacity = seating_capacity
        vehicle.fuel_type = fuel_type
        vehicle.status = request.form.get("status", "Available")
        vehicle.registration_expiry = parse_date(
            request.form.get("registration_expiry")
        )
        vehicle.insurance_expiry = parse_date(
            request.form.get("insurance_expiry")
        )
        vehicle.notes = request.form.get("notes", "").strip()

        try:
            db.session.commit()
            flash("Vehicle updated successfully.", "success")
            return redirect(url_for("vehicles.index"))

        except IntegrityError:
            db.session.rollback()
            flash("This vehicle number already exists.", "error")

    return render_template("vehicle_form.html", vehicle=vehicle)


@vehicles_bp.route("/delete/<int:vehicle_id>", methods=["POST"])
@login_required
def delete(vehicle_id):

    vehicle = db.get_or_404(Vehicle, vehicle_id)

    db.session.delete(vehicle)
    db.session.commit()

    flash("Vehicle deleted successfully.", "success")

    return redirect(url_for("vehicles.index"))


def parse_date(value):

    if not value:
        return None

    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None
