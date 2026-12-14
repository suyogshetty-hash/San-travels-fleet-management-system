
from datetime import date
from decimal import Decimal

from flask import Blueprint, render_template, request
from flask_login import login_required

from models import Vehicle, Driver, Customer, TripSheet, Payment, Expense


reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("/", methods=["GET"])
@login_required
def index():

    start_date_text = request.args.get("start_date", "")
    end_date_text = request.args.get("end_date", "")

    start_date = None
    end_date = None

    try:
        if start_date_text:
            start_date = date.fromisoformat(start_date_text)

        if end_date_text:
            end_date = date.fromisoformat(end_date_text)

        if start_date and end_date and start_date > end_date:
            start_date, end_date = end_date, start_date

    except ValueError:
        start_date = None
        end_date = None
        start_date_text = ""
        end_date_text = ""

    # Base queries
    trips_query = TripSheet.query
    payments_query = Payment.query
    expenses_query = Expense.query

    # Apply date filters
    if start_date:
        trips_query = trips_query.filter(
            TripSheet.trip_date >= start_date
        )
        payments_query = payments_query.filter(
            Payment.payment_date >= start_date
        )
        expenses_query = expenses_query.filter(
            Expense.expense_date >= start_date
        )

    if end_date:
        trips_query = trips_query.filter(
            TripSheet.trip_date <= end_date
        )
        payments_query = payments_query.filter(
            Payment.payment_date <= end_date
        )
        expenses_query = expenses_query.filter(
            Expense.expense_date <= end_date
        )

    # Fetch records
    trips = trips_query.order_by(
        TripSheet.trip_date.desc()
    ).all()

    payments = payments_query.order_by(
        Payment.payment_date.desc()
    ).all()

    expenses = expenses_query.order_by(
        Expense.expense_date.desc()
    ).all()

    # Summary counts
    total_vehicles = Vehicle.query.count()
    total_drivers = Driver.query.count()
    total_customers = Customer.query.count()

    total_trips = len(trips)

    completed_trips = sum(
        1 for trip in trips
        if (trip.status or "").lower() == "completed"
    )

    # Calculate received payments
    paid_payment_records = [
        payment for payment in payments
        if (payment.status or "").lower()
        in ["paid", "received", "completed"]
    ]

    total_received = sum(
        (
            payment.amount or Decimal("0.00")
            for payment in paid_payment_records
        ),
        Decimal("0.00")
    )

    # Calculate expenses
    total_expenses = sum(
        (
            expense.amount or Decimal("0.00")
            for expense in expenses
        ),
        Decimal("0.00")
    )

    return render_template(
        "reports.html",
        total_vehicles=total_vehicles,
        total_drivers=total_drivers,
        total_customers=total_customers,
        total_trips=total_trips,
        completed_trips=completed_trips,

        # Both names are provided for template compatibility
        received_payments=total_received,
        total_payments=total_received,

        total_expenses=total_expenses,

        trips=trips,
        payments=payments,
        expenses=expenses,

        start_date=start_date_text,
        end_date=end_date_text
    )
