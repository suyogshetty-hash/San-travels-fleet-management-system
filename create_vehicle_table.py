
from app import app
from extensions import db
from models import Vehicle

with app.app_context():
    db.create_all()
    print("Vehicle database table created successfully.")
