"""Secure CLI utility for creating or resetting an administrator account."""

import argparse
import getpass
from werkzeug.security import generate_password_hash
from auth import is_valid_email
from database import get_db, init_db


def main():
    parser = argparse.ArgumentParser(description="Create or update an administrator account.")
    parser.add_argument("--name", help="Administrator full name")
    parser.add_argument("--email", help="Administrator email address")
    parser.add_argument("--mobile", default="0000000000", help="Administrator mobile number")
    parser.add_argument("--password", help="Administrator password (prefer interactive prompt)")
    args = parser.parse_args()

    init_db()
    name = (args.name or input("Admin Full Name [Municipal Administrator]: ")).strip() or "Municipal Administrator"
    email = (args.email or input("Admin Email: ")).strip().lower()
    if not is_valid_email(email):
        raise SystemExit("Error: Please enter a valid email address.")

    password = args.password
    if not password:
        password = getpass.getpass("Admin Password (min 8 chars): ")
        confirm = getpass.getpass("Confirm Password: ")
        if password != confirm:
            raise SystemExit("Error: Passwords do not match.")

    if len(password) < 8:
        raise SystemExit("Error: Password must be at least 8 characters long.")

    conn = get_db()
    existing = conn.execute("SELECT user_id, role FROM Users WHERE lower(email) = ?", (email,)).fetchone()
    pw_hash = generate_password_hash(password)
    if existing:
        conn.execute(
            "UPDATE Users SET full_name = ?, password_hash = ?, role = 'admin', is_active = 1 WHERE user_id = ?",
            (name, pw_hash, existing["user_id"]),
        )
        print(f"Updated administrator account for {email}.")
    else:
        conn.execute(
            """
            INSERT INTO Users (full_name, email, mobile, password_hash, address, role)
            VALUES (?, ?, ?, ?, 'Municipal Headquarters', 'admin')
            """,
            (name, email, args.mobile, pw_hash),
        )
        print(f"Created administrator account for {email}.")
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
