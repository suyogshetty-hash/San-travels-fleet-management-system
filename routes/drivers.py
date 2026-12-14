
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from extensions import db
from models import Driver, Vehicle
from datetime import datetime

drivers_bp = Blueprint("drivers", __name__, url_prefix="/drivers")


@drivers_bp.route("/")
@login_required
def list_drivers():
    drivers = Driver.query.order_by(Driver.id.desc()).all()
    return render_template("drivers.html", drivers=drivers)


@drivers_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_driver():
    vehicles = Vehicle.query.order_by(Vehicle.vehicle_number).all()

    if request.method == "POST":
        licence = request.form.get("licence_number", "").strip().upper()

        if Driver.query.filter_by(licence_number=licence).first():
            flash("This licence number already exists.", "error")
            return render_template("driver_form.html", driver=None, vehicles=vehicles)

        driver = Driver(
            full_name=request.form.get("full_name", "").strip(),
            phone_number=request.form.get("phone_number", "").strip(),
            licence_number=licence,
            licence_expiry=datetime.strptime(
                request.form["licence_expiry"], "%Y-%m-%d"
            ).date() if request.form.get("licence_expiry") else None,
            address=request.form.get("address", "").strip(),
            status=request.form.get("status", "Available"),
            vehicle_id=int(request.form["vehicle_id"])
            if request.form.get("vehicle_id") else None
        )

        if not driver.full_name or not driver.phone_number or not driver.licence_number:
            flash("Please fill in all required fields.", "error")
            return render_template("driver_form.html", driver=None, vehicles=vehicles)

        db.session.add(driver)
        db.session.commit()
        flash("Driver added successfully.", "success")
        return redirect(url_for("drivers.list_drivers"))

    return render_template("driver_form.html", driver=None, vehicles=vehicles)


@drivers_bp.route("/edit/<int:driver_id>", methods=["GET", "POST"])
@login_required
def edit_driver(driver_id):
    driver = db.get_or_404(Driver, driver_id)
    vehicles = Vehicle.query.order_by(Vehicle.vehicle_number).all()

    if request.method == "POST":
        licence = request.form.get("licence_number", "").strip().upper()

        existing = Driver.query.filter(
            Driver.licence_number == licence,
            Driver.id != driver.id
        ).first()

        if existing:
            flash("This licence number already belongs to another driver.", "error")
            return render_template("driver_form.html", driver=driver, vehicles=vehicles)

        driver.full_name = request.form.get("full_name", "").strip()
        driver.phone_number = request.form.get("phone_number", "").strip()
        driver.licence_number = licence
        driver.licence_expiry = datetime.strptime(
            request.form["licence_expiry"], "%Y-%m-%d"
        ).date() if request.form.get("licence_expiry") else None
        driver.address = request.form.get("address", "").strip()
        driver.status = request.form.get("status", "Available")
        driver.vehicle_id = int(request.form["vehicle_id"]) if request.form.get("vehicle_id") else None

        db.session.commit()
        flash("Driver updated successfully.", "success")
        return redirect(url_for("drivers.list_drivers"))

    return render_template("driver_form.html", driver=driver, vehicles=vehicles)


@drivers_bp.route("/delete/<int:driver_id>", methods=["POST"])
@login_required
def delete_driver(driver_id):
    driver = db.get_or_404(Driver, driver_id)
    db.session.delete(driver)
    db.session.commit()
    flash("Driver deleted successfully.", "success")
    return redirect(url_for("drivers.list_drivers"))
