
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash
)
from flask_login import login_required
from sqlalchemy import or_
from datetime import datetime
from decimal import Decimal, InvalidOperation

from extensions import db
from models import TripSheet, Vehicle, Driver, Customer


tripsheets_bp = Blueprint(
    "tripsheets",
    __name__,
    url_prefix="/tripsheets"
)

TRIP_STATUSES = [
    "Planned",
    "In Progress",
    "Completed",
    "Cancelled"
]


def get_form_data():
    return {
        "vehicle_id": request.form.get("vehicle_id", "").strip(),
        "driver_id": request.form.get("driver_id", "").strip(),
        "customer_id": request.form.get("customer_id", "").strip(),
        "trip_date": request.form.get("trip_date", "").strip(),
        "starting_location": request.form.get("starting_location", "").strip(),
        "ending_location": request.form.get("ending_location", "").strip(),
        "start_odometer": request.form.get("start_odometer", "").strip(),
        "end_odometer": request.form.get("end_odometer", "").strip(),
        "status": request.form.get("status", "Planned").strip(),
        "notes": request.form.get("notes", "").strip()
    }


def validate_trip(data):
    try:
        vehicle_id = int(data["vehicle_id"])
        driver_id = int(data["driver_id"])
        customer_id = int(data["customer_id"])

        vehicle = db.session.get(Vehicle, vehicle_id)
        driver = db.session.get(Driver, driver_id)
        customer = db.session.get(Customer, customer_id)

        if not vehicle or not driver or not customer:
            raise ValueError("Select valid vehicle, driver and customer.")

        trip_date = datetime.strptime(
            data["trip_date"], "%Y-%m-%d"
        ).date()

        start_odometer = Decimal(data["start_odometer"])

        if not start_odometer.is_finite() or start_odometer < 0:
            raise ValueError("Enter a valid starting odometer reading.")

        end_odometer = None

        if data["end_odometer"]:
            end_odometer = Decimal(data["end_odometer"])

            if not end_odometer.is_finite() or end_odometer < start_odometer:
                raise ValueError(
                    "Ending odometer must be greater than or equal to starting odometer."
                )

        if data["status"] not in TRIP_STATUSES:
            raise ValueError("Select a valid trip status.")

        if not data["starting_location"] or not data["ending_location"]:
            raise ValueError("Enter both starting and ending locations.")

        return {
            "vehicle_id": vehicle_id,
            "driver_id": driver_id,
            "customer_id": customer_id,
            "trip_date": trip_date,
            "starting_location": data["starting_location"],
            "ending_location": data["ending_location"],
            "start_odometer": start_odometer,
            "end_odometer": end_odometer,
            "status": data["status"],
            "notes": data["notes"] or None
        }

    except (ValueError, InvalidOperation):
        raise ValueError(
            "Please check all trip details and enter valid values."
        )


def get_form_options():
    return {
        "vehicles": Vehicle.query.order_by(
            Vehicle.vehicle_number.asc()
        ).all(),
        "drivers": Driver.query.order_by(
            Driver.full_name.asc()
        ).all(),
        "customers": Customer.query.order_by(
            Customer.full_name.asc()
        ).all(),
        "trip_statuses": TRIP_STATUSES
    }


@tripsheets_bp.route("/")
@login_required
def list_tripsheets():
    search = request.args.get("search", "").strip()

    query = (
        TripSheet.query
        .join(Vehicle)
        .join(Driver)
        .join(Customer)
    )

    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                Vehicle.vehicle_number.ilike(term),
                Driver.full_name.ilike(term),
                Customer.full_name.ilike(term),
                TripSheet.starting_location.ilike(term),
                TripSheet.ending_location.ilike(term),
                TripSheet.status.ilike(term)
            )
        )

    tripsheets = query.order_by(
        TripSheet.id.desc()
    ).all()

    return render_template(
        "tripsheets.html",
        tripsheets=tripsheets,
        search=search
    )


@tripsheets_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_tripsheet():
    if request.method == "POST":
        data = get_form_data()

        try:
            values = validate_trip(data)
        except ValueError as error:
            flash(str(error), "error")
        else:
            tripsheet = TripSheet(**values)
            db.session.add(tripsheet)
            db.session.commit()

            flash("Trip sheet added successfully.", "success")
            return redirect(url_for("tripsheets.list_tripsheets"))

    return render_template(
        "tripsheet_form.html",
        tripsheet=None,
        **get_form_options()
    )


@tripsheets_bp.route(
    "/edit/<int:tripsheet_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_tripsheet(tripsheet_id):
    tripsheet = db.get_or_404(TripSheet, tripsheet_id)

    if request.method == "POST":
        data = get_form_data()

        try:
            values = validate_trip(data)
        except ValueError as error:
            flash(str(error), "error")
        else:
            for field, value in values.items():
                setattr(tripsheet, field, value)

            db.session.commit()

            flash("Trip sheet updated successfully.", "success")
            return redirect(url_for("tripsheets.list_tripsheets"))

    return render_template(
        "tripsheet_form.html",
        tripsheet=tripsheet,
        **get_form_options()
    )


@tripsheets_bp.route(
    "/delete/<int:tripsheet_id>",
    methods=["POST"]
)
@login_required
def delete_tripsheet(tripsheet_id):
    tripsheet = db.get_or_404(TripSheet, tripsheet_id)

    db.session.delete(tripsheet)
    db.session.commit()

    flash("Trip sheet deleted successfully.", "success")
    return redirect(url_for("tripsheets.list_tripsheets"))
