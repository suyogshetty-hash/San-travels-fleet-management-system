
import os
import getpass
import pyotp
import qrcode

from app import app
from extensions import db
from models import Admin


with app.app_context():

    # Create database tables if they do not exist
    db.create_all()

    print("\n===== SAN TRAVELS ADMIN SETUP =====\n")

    email = input("Enter administrator email: ").strip().lower()

    if not email or "@" not in email:
        print("Please enter a valid email address.")
        raise SystemExit

    existing_admin = Admin.query.filter_by(email=email).first()

    if existing_admin:
        print("An administrator with this email already exists.")
        raise SystemExit

    password = getpass.getpass("Create password: ")
    confirm_password = getpass.getpass("Confirm password: ")

    if password != confirm_password:
        print("Passwords do not match.")
        raise SystemExit

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        raise SystemExit

    # Generate a unique authenticator secret
    secret = pyotp.random_base32()

    admin = Admin(email=email)
    admin.set_password(password)
    admin.set_totp_secret(secret)

    db.session.add(admin)
    db.session.commit()

    # Create authenticator QR code
    totp = pyotp.TOTP(secret)

    provisioning_uri = totp.provisioning_uri(
        name=email,
        issuer_name="SAN TRAVELS"
    )

    qr = qrcode.make(provisioning_uri)

    qr_folder = os.path.join(app.instance_path, "setup")
    os.makedirs(qr_folder, exist_ok=True)

    qr_path = os.path.join(qr_folder, "authenticator_qr.png")
    qr.save(qr_path)

    print("\nAdministrator account created successfully.")
    print("Your authenticator QR code is saved at:")
    print(qr_path)

    print("\nNext steps:")
    print("1. Open the QR image.")
    print("2. Scan it using Google Authenticator or another TOTP app.")
    print("3. Confirm that the app displays a 6-digit SAN TRAVELS code.")
    print("4. Keep your authenticator app and its backup safe.")
    print("\nDo not share the QR image with anyone.")
