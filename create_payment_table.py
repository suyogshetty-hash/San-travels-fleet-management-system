
from app import app
from extensions import db
from models import Payment

with app.app_context():
    db.create_all()
    print("Payments table created successfully.")

