
from app import app
from extensions import db
from models import Admin, Vehicle, Driver

with app.app_context():
    db.create_all()
    print("Database updated successfully. Driver table is ready.")
