
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash
)
from flask_login import login_required
from sqlalchemy import or_
from datetime import datetime
from decimal import Decimal, InvalidOperation

from extensions import db
from models import Payment, Customer


payments_bp = Blueprint(
    "payments",
    __name__,
    url_prefix="/payments"
)

PAYMENT_METHODS = [
    "Cash",
    "UPI",
    "Bank Transfer",
    "Card",
    "Cheque"
]

PAYMENT_STATUSES = [
    "Received",
    "Pending",
    "Failed"
]


# PAYMENT LIST AND SEARCH
@payments_bp.route("/")
@login_required
def list_payments():

    search = request.args.get("search", "").strip()

    query = Payment.query.join(Customer)

    if search:
        query = query.filter(
            or_(
                Customer.full_name.ilike(f"%{search}%"),
                Customer.company_name.ilike(f"%{search}%"),
                Payment.transaction_reference.ilike(f"%{search}%"),
                Payment.payment_method.ilike(f"%{search}%")
            )
        )

    payments = query.order_by(
        Payment.id.desc()
    ).all()

    return render_template(
        "payments.html",
        payments=payments,
        search=search
    )


# ADD PAYMENT
@payments_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_payment():

    customers = Customer.query.order_by(
        Customer.full_name.asc()
    ).all()

    if request.method == "POST":

        customer_id = request.form.get("customer_id", "").strip()
        amount_text = request.form.get("amount", "").strip()
        payment_date_text = request.form.get("payment_date", "").strip()
        payment_method = request.form.get("payment_method", "").strip()
        transaction_reference = request.form.get(
            "transaction_reference", ""
        ).strip()
        status = request.form.get("status", "Received").strip()
        notes = request.form.get("notes", "").strip()

        try:
            customer_id = int(customer_id)
            amount = Decimal(amount_text)
            payment_date = datetime.strptime(
                payment_date_text, "%Y-%m-%d"
            )

            customer = db.session.get(Customer, customer_id)

            if not customer:
                raise ValueError("Please select a valid customer.")

            if not amount.is_finite() or amount <= 0:
                raise ValueError("Enter a valid payment amount.")

            if payment_method not in PAYMENT_METHODS:
                raise ValueError("Please select a valid payment method.")

            if status not in PAYMENT_STATUSES:
                raise ValueError("Please select a valid payment status.")

        except (ValueError, InvalidOperation):
            flash(
                "Please check the customer, amount, date, method and status.",
                "error"
            )

        else:
            payment = Payment(
                customer_id=customer_id,
                amount=amount,
                payment_date=payment_date,
                payment_method=payment_method,
                transaction_reference=transaction_reference or None,
                status=status,
                notes=notes or None
            )

            db.session.add(payment)
            db.session.commit()

            flash("Payment recorded successfully.", "success")

            return redirect(url_for("payments.list_payments"))

    return render_template(
        "payment_form.html",
        payment=None,
        customers=customers,
        payment_methods=PAYMENT_METHODS,
        payment_statuses=PAYMENT_STATUSES
    )


# EDIT PAYMENT
@payments_bp.route("/edit/<int:payment_id>", methods=["GET", "POST"])
@login_required
def edit_payment(payment_id):

    payment = db.get_or_404(Payment, payment_id)

    customers = Customer.query.order_by(
        Customer.full_name.asc()
    ).all()

    if request.method == "POST":

        customer_id = request.form.get("customer_id", "").strip()
        amount_text = request.form.get("amount", "").strip()
        payment_date_text = request.form.get("payment_date", "").strip()
        payment_method = request.form.get("payment_method", "").strip()
        transaction_reference = request.form.get(
            "transaction_reference", ""
        ).strip()
        status = request.form.get("status", "").strip()
        notes = request.form.get("notes", "").strip()

        try:
            customer_id = int(customer_id)
            amount = Decimal(amount_text)
            payment_date = datetime.strptime(
                payment_date_text, "%Y-%m-%d"
            )

            customer = db.session.get(Customer, customer_id)

            if not customer:
                raise ValueError("Please select a valid customer.")

            if not amount.is_finite() or amount <= 0:
                raise ValueError("Enter a valid payment amount.")

            if payment_method not in PAYMENT_METHODS:
                raise ValueError("Please select a valid payment method.")

            if status not in PAYMENT_STATUSES:
                raise ValueError("Please select a valid payment status.")

        except (ValueError, InvalidOperation):
            flash(
                "Please check the customer, amount, date, method and status.",
                "error"
            )

        else:
            payment.customer_id = customer_id
            payment.amount = amount
            payment.payment_date = payment_date
            payment.payment_method = payment_method
            payment.transaction_reference = transaction_reference or None
            payment.status = status
            payment.notes = notes or None

            db.session.commit()

            flash("Payment updated successfully.", "success")

            return redirect(url_for("payments.list_payments"))

    return render_template(
        "payment_form.html",
        payment=payment,
        customers=customers,
        payment_methods=PAYMENT_METHODS,
        payment_statuses=PAYMENT_STATUSES
    )


# DELETE PAYMENT
@payments_bp.route("/delete/<int:payment_id>", methods=["POST"])
@login_required
def delete_payment(payment_id):

    payment = db.get_or_404(Payment, payment_id)

    db.session.delete(payment)
    db.session.commit()

    flash("Payment deleted successfully.", "success")

    return redirect(url_for("payments.list_payments"))
