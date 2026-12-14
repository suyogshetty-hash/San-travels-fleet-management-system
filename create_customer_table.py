
from app import app
from extensions import db
from models import Customer

with app.app_context():
    db.create_all()
    print("Customer table created successfully.")
