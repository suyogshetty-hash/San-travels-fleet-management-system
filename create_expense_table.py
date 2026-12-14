
from app import app
from extensions import db
from models import Expense

with app.app_context():
    db.create_all()
    print("Expenses table created successfully.")
