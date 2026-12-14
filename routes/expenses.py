
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from sqlalchemy import or_
from datetime import datetime
from decimal import Decimal, InvalidOperation

from extensions import db
from models import Expense, Vehicle

expenses_bp = Blueprint("expenses", __name__, url_prefix="/expenses")

EXPENSE_CATEGORIES = [
    "Fuel", "Maintenance", "Repair", "Toll",
    "Parking", "Insurance", "Permit", "Other"
]

PAYMENT_METHODS = ["Cash", "UPI", "Bank Transfer", "Card", "Cheque"]


def get_expense_options():
    return {
        "vehicles": Vehicle.query.order_by(Vehicle.vehicle_number).all(),
        "categories": EXPENSE_CATEGORIES,
        "payment_methods": PAYMENT_METHODS
    }


@expenses_bp.route("/")
@login_required
def list_expenses():
    search = request.args.get("search", "").strip()

    query = Expense.query.outerjoin(Vehicle)

    if search:
        term = f"%{search}%"
        query = query.filter(or_(
            Expense.category.ilike(term),
            Expense.vendor.ilike(term),
            Expense.reference_number.ilike(term),
            Vehicle.vehicle_number.ilike(term)
        ))

    expenses = query.order_by(Expense.expense_date.desc(), Expense.id.desc()).all()

    return render_template(
        "expenses.html",
        expenses=expenses,
        search=search
    )


@expenses_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_expense():
    if request.method == "POST":
        try:
            vehicle_text = request.form.get("vehicle_id", "").strip()
            vehicle_id = int(vehicle_text) if vehicle_text else None

            if vehicle_id is not None and not db.session.get(Vehicle, vehicle_id):
                raise ValueError()

            expense_date = datetime.strptime(
                request.form.get("expense_date", "").strip(), "%Y-%m-%d"
            ).date()

            category = request.form.get("category", "").strip()
            amount = Decimal(request.form.get("amount", "").strip())
            payment_method = request.form.get("payment_method", "").strip()

            if category not in EXPENSE_CATEGORIES:
                raise ValueError()

            if not amount.is_finite() or amount <= 0:
                raise ValueError()

            if payment_method not in PAYMENT_METHODS:
                raise ValueError()

        except (ValueError, InvalidOperation):
            flash("Please enter valid expense details.", "error")
        else:
            expense = Expense(
                vehicle_id=vehicle_id,
                expense_date=expense_date,
                category=category,
                amount=amount,
                payment_method=payment_method,
                vendor=request.form.get("vendor", "").strip() or None,
                reference_number=request.form.get("reference_number", "").strip() or None,
                notes=request.form.get("notes", "").strip() or None
            )

            db.session.add(expense)
            db.session.commit()

            flash("Expense recorded successfully.", "success")
            return redirect(url_for("expenses.list_expenses"))

    return render_template(
        "expense_form.html",
        expense=None,
        **get_expense_options()
    )


@expenses_bp.route("/edit/<int:expense_id>", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id):
    expense = db.get_or_404(Expense, expense_id)

    if request.method == "POST":
        try:
            vehicle_text = request.form.get("vehicle_id", "").strip()
            vehicle_id = int(vehicle_text) if vehicle_text else None

            if vehicle_id is not None and not db.session.get(Vehicle, vehicle_id):
                raise ValueError()

            expense_date = datetime.strptime(
                request.form.get("expense_date", "").strip(), "%Y-%m-%d"
            ).date()

            category = request.form.get("category", "").strip()
            amount = Decimal(request.form.get("amount", "").strip())
            payment_method = request.form.get("payment_method", "").strip()

            if category not in EXPENSE_CATEGORIES:
                raise ValueError()

            if not amount.is_finite() or amount <= 0:
                raise ValueError()

            if payment_method not in PAYMENT_METHODS:
                raise ValueError()

        except (ValueError, InvalidOperation):
            flash("Please enter valid expense details.", "error")
        else:
            expense.vehicle_id = vehicle_id
            expense.expense_date = expense_date
            expense.category = category
            expense.amount = amount
            expense.payment_method = payment_method
            expense.vendor = request.form.get("vendor", "").strip() or None
            expense.reference_number = request.form.get("reference_number", "").strip() or None
            expense.notes = request.form.get("notes", "").strip() or None

            db.session.commit()

            flash("Expense updated successfully.", "success")
            return redirect(url_for("expenses.list_expenses"))

    return render_template(
        "expense_form.html",
        expense=expense,
        **get_expense_options()
    )


@expenses_bp.route("/delete/<int:expense_id>", methods=["POST"])
@login_required
def delete_expense(expense_id):
    expense = db.get_or_404(Expense, expense_id)

    db.session.delete(expense)
    db.session.commit()

    flash("Expense deleted successfully.", "success")
    return redirect(url_for("expenses.list_expenses"))
