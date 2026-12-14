
import os

from flask import Flask, redirect, url_for

from config import Config
from extensions import (
    db, login_manager, migrate, csrf, limiter, bcrypt
)


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    os.makedirs(app.instance_path, exist_ok=True)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY is missing from .env")

    if not app.config.get("TOTP_ENCRYPTION_KEY"):
        raise RuntimeError("TOTP_ENCRYPTION_KEY is missing from .env")

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    limiter.init_app(app)
    bcrypt.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to continue."

    from models import Admin, Vehicle, Driver, Customer, Payment, TripSheet, Expense

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(Admin, int(user_id))
        except (ValueError, TypeError):
            return None

    from routes.auth import auth_bp
    from routes.vehicles import vehicles_bp
    from routes.drivers import drivers_bp
    from routes.customers import customers_bp
    from routes.payments import payments_bp
    from routes.tripsheets import tripsheets_bp
    from routes.expenses import expenses_bp
    from routes.reports import reports_bp
    from routes.backups import backups_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(vehicles_bp)
    app.register_blueprint(drivers_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(tripsheets_bp)
    app.register_blueprint(expenses_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(backups_bp)

    @app.route("/")
    def index():
        return redirect(url_for("auth.login"))

    @app.route("/health")
    def health():
        return {
            "status": "running",
            "application": "SAN TRAVELS"
        }

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
