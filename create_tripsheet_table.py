
from app import app
from extensions import db
from models import TripSheet

with app.app_context():
    db.create_all()
    print("Trip Sheets table created successfully.")
