
import csv
import io
import os
import sqlite3
import tempfile

from datetime import datetime
from flask import (
    Blueprint, render_template, Response,
    send_file, flash, redirect, url_for, after_this_request
)
from flask_login import login_required

from sqlalchemy.engine import make_url

from extensions import db
from models import Vehicle, Driver, Customer, TripSheet, Payment, Expense

backups_bp = Blueprint("backups", __name__, url_prefix="/backups")


def csv_response(filename, headers, rows):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerows(rows)

    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


@backups_bp.route("/")
@login_required
def index():
    return render_template("backups.html")


@backups_bp.route("/export/<string:record_type>")
@login_required
def export_csv(record_type):
    if record_type == "vehicles":
        records = Vehicle.query.order_by(Vehicle.id).all()
        headers = ["Vehicle Number", "Type", "Make/Model", "Capacity", "Fuel", "Status"]
        rows = [[r.vehicle_number, r.vehicle_type, r.make_model,
                 r.seating_capacity, r.fuel_type, r.status] for r in records]

    elif record_type == "drivers":
        records = Driver.query.order_by(Driver.id).all()
        headers = ["Name", "Phone", "Licence Number", "Licence Expiry", "Status", "Vehicle"]
        rows = [[r.full_name, r.phone_number, r.licence_number,
                 r.licence_expiry, r.status,
                 r.vehicle.vehicle_number if r.vehicle else ""] for r in records]

    elif record_type == "customers":
        records = Customer.query.order_by(Customer.id).all()
        headers = ["Name", "Company", "Phone", "Email", "GST Number"]
        rows = [[r.full_name, r.company_name, r.phone_number,
                 r.email, r.gst_number] for r in records]

    elif record_type == "tripsheets":
        records = TripSheet.query.order_by(TripSheet.id).all()
        headers = ["Date", "Vehicle", "Driver", "Customer", "From", "To",
                   "Start Odometer", "End Odometer", "Status"]
        rows = [[r.trip_date, r.vehicle.vehicle_number, r.driver.full_name,
                 r.customer.full_name, r.starting_location, r.ending_location,
                 r.start_odometer, r.end_odometer, r.status] for r in records]

    elif record_type == "payments":
        records = Payment.query.order_by(Payment.id).all()
        headers = ["Date", "Customer", "Amount", "Method", "Reference", "Status"]
        rows = [[r.payment_date, r.customer.full_name, r.amount,
                 r.payment_method, r.transaction_reference, r.status] for r in records]

    elif record_type == "expenses":
        records = Expense.query.order_by(Expense.id).all()
        headers = ["Date", "Vehicle", "Category", "Amount", "Method",
                   "Vendor", "Reference"]
        rows = [[r.expense_date,
                 r.vehicle.vehicle_number if r.vehicle else "",
                 r.category, r.amount, r.payment_method,
                 r.vendor, r.reference_number] for r in records]

    else:
        flash("Unknown export type.", "error")
        return redirect(url_for("backups.index"))

    return csv_response(f"san_travels_{record_type}.csv", headers, rows)


@backups_bp.route("/database")
@login_required
def database_backup():
    database_url = make_url(db.engine.url)

    if database_url.get_backend_name() != "sqlite":
        flash(
            "Direct database backup is currently available for SQLite only.",
            "error"
        )
        return redirect(url_for("backups.index"))

    source = db.engine.raw_connection()
    temp_file = tempfile.NamedTemporaryFile(
        prefix="san_travels_backup_",
        suffix=".db",
        delete=False
    )
    backup_path = temp_file.name
    temp_file.close()

    try:
        destination = sqlite3.connect(backup_path)
        source.backup(destination)
        destination.close()
    except Exception:
        if os.path.exists(backup_path):
            os.remove(backup_path)
        raise
    finally:
        source.close()

    @after_this_request
    def remove_temporary_backup(response):
        try:
            os.remove(backup_path)
        except OSError:
            pass
        return response

    filename = f"san_travels_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"

    return send_file(
        backup_path,
        as_attachment=True,
        download_name=filename,
        mimetype="application/x-sqlite3"
    )
