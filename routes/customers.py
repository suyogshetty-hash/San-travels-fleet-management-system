
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash
)
from flask_login import login_required
from sqlalchemy import or_

from extensions import db
from models import Customer


customers_bp = Blueprint(
    "customers",
    __name__,
    url_prefix="/customers"
)


# CUSTOMER LIST AND SEARCH
@customers_bp.route("/")
@login_required
def list_customers():

    search = request.args.get("search", "").strip()

    query = Customer.query

    if search:
        query = query.filter(
            or_(
                Customer.full_name.ilike(f"%{search}%"),
                Customer.company_name.ilike(f"%{search}%"),
                Customer.phone_number.ilike(f"%{search}%"),
                Customer.email.ilike(f"%{search}%")
            )
        )

    customers = query.order_by(
        Customer.id.desc()
    ).all()

    return render_template(
        "customers.html",
        customers=customers,
        search=search
    )


# ADD CUSTOMER
@customers_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_customer():

    if request.method == "POST":

        customer_type = request.form.get(
            "customer_type", "Individual"
        ).strip()

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        company_name = request.form.get(
            "company_name", ""
        ).strip()

        phone_number = request.form.get(
            "phone_number", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        gst_number = request.form.get(
            "gst_number", ""
        ).strip().upper()

        address = request.form.get(
            "address", ""
        ).strip()

        notes = request.form.get(
            "notes", ""
        ).strip()

        if customer_type not in ["Individual", "Corporate"]:
            flash("Please select a valid customer type.", "error")

        elif not full_name or not phone_number:
            flash("Name and phone number are required.", "error")

        elif customer_type == "Corporate" and not company_name:
            flash("Company name is required for corporate customers.", "error")

        else:
            customer = Customer(
                customer_type=customer_type,
                full_name=full_name,
                company_name=company_name or None,
                phone_number=phone_number,
                email=email or None,
                gst_number=gst_number or None,
                address=address or None,
                notes=notes or None
            )

            db.session.add(customer)
            db.session.commit()

            flash("Customer added successfully.", "success")

            return redirect(url_for("customers.list_customers"))

    return render_template("customer_form.html", customer=None)


# EDIT CUSTOMER
@customers_bp.route("/edit/<int:customer_id>", methods=["GET", "POST"])
@login_required
def edit_customer(customer_id):

    customer = db.get_or_404(Customer, customer_id)

    if request.method == "POST":

        customer_type = request.form.get(
            "customer_type", "Individual"
        ).strip()

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        company_name = request.form.get(
            "company_name", ""
        ).strip()

        phone_number = request.form.get(
            "phone_number", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        gst_number = request.form.get(
            "gst_number", ""
        ).strip().upper()

        address = request.form.get(
            "address", ""
        ).strip()

        notes = request.form.get(
            "notes", ""
        ).strip()

        if customer_type not in ["Individual", "Corporate"]:
            flash("Please select a valid customer type.", "error")

        elif not full_name or not phone_number:
            flash("Name and phone number are required.", "error")

        elif customer_type == "Corporate" and not company_name:
            flash("Company name is required for corporate customers.", "error")

        else:
            customer.customer_type = customer_type
            customer.full_name = full_name
            customer.company_name = company_name or None
            customer.phone_number = phone_number
            customer.email = email or None
            customer.gst_number = gst_number or None
            customer.address = address or None
            customer.notes = notes or None

            db.session.commit()

            flash("Customer updated successfully.", "success")

            return redirect(url_for("customers.list_customers"))

    return render_template(
        "customer_form.html",
        customer=customer
    )


# DELETE CUSTOMER
@customers_bp.route("/delete/<int:customer_id>", methods=["POST"])
@login_required
def delete_customer(customer_id):

    customer = db.get_or_404(Customer, customer_id)

    db.session.delete(customer)
    db.session.commit()

    flash("Customer deleted successfully.", "success")

    return redirect(url_for("customers.list_customers"))
