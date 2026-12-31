import hashlib
import os
import re
import secrets
import uuid
from functools import wraps
from flask import jsonify, request, session
from PIL import Image
import config
from database import get_db

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MOBILE_REGEX = re.compile(r"^[0-9+\-\s()]{7,18}$")


def sanitize_text(value, max_len=2000):
    if value is None:
        return ""
    text = str(value).strip()
    # Remove null bytes and excessive control characters while preserving newlines
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return text[:max_len]


def is_valid_email(email):
    return bool(email and EMAIL_REGEX.match(email.strip()))


def is_valid_mobile(mobile):
    return bool(mobile and MOBILE_REGEX.match(mobile.strip()))


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    conn = get_db()
    user = conn.execute(
        "SELECT user_id, full_name, email, mobile, address, role, is_active, created_at FROM Users WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    conn.close()
    if not user or not user["is_active"]:
        session.clear()
        return None
    return dict(user)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required. Please log in."}), 401
        return fn(user, *args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Administrator authentication required."}), 401
        if user["role"] != "admin":
            return jsonify({"error": "Forbidden: Administrator access only."}), 403
        return fn(user, *args, **kwargs)

    return wrapper


def validate_and_save_image(file_storage, prefix="img"):
    """Validate extension, size, and actual image content using Pillow, then save with a UUID filename."""
    if not file_storage or not file_storage.filename:
        raise ValueError("Empty file provided.")

    filename = file_storage.filename
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in config.ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(
            f"Unsupported image type '.{ext}'. Allowed types: JPG, JPEG, PNG, WEBP."
        )

    file_storage.stream.seek(0, os.SEEK_END)
    size = file_storage.stream.tell()
    file_storage.stream.seek(0)

    if size == 0:
        raise ValueError("Uploaded file is empty.")
    if size > config.MAX_IMAGE_SIZE_BYTES:
        raise ValueError("Image size exceeds the 5 MB limit.")

    try:
        img = Image.open(file_storage.stream)
        img.verify()
        file_storage.stream.seek(0)
        img_format = (img.format or "").upper()
        if img_format not in {"JPEG", "PNG", "WEBP"}:
            raise ValueError("Uploaded file content is not a valid JPG, PNG, or WEBP image.")
    except ValueError:
        raise
    except Exception:
        raise ValueError("Corrupted or invalid image file.")

    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    safe_name = f"{prefix}_{uuid.uuid4().hex}.{ext}"
    dest_path = os.path.join(config.UPLOAD_DIR, safe_name)
    file_storage.stream.seek(0)
    file_storage.save(dest_path)
    return f"/uploads/{safe_name}"


def log_admin_action(conn, admin_id, action, target_type="complaint", target_id=None, details=""):
    ip = request.remote_addr or ""
    conn.execute(
        """
        INSERT INTO Admin_Activity_Logs (admin_id, action, target_type, target_id, details, ip_address)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (admin_id, action, target_type, target_id, details, ip),
    )


def notify_user(conn, user_id, complaint_id, message, notif_type="info"):
    if not user_id:
        return
    conn.execute(
        """
        INSERT INTO Notifications (user_id, complaint_id, message, type)
        VALUES (?, ?, ?, ?)
        """,
        (user_id, complaint_id, message, notif_type),
    )


def notify_admins(conn, complaint_id, message, notif_type="info"):
    admins = conn.execute("SELECT user_id FROM Users WHERE role = 'admin' AND is_active = 1").fetchall()
    for admin in admins:
        conn.execute(
            """
            INSERT INTO Notifications (user_id, complaint_id, message, type)
            VALUES (?, ?, ?, ?)
            """,
            (admin["user_id"], complaint_id, message, notif_type),
        )


def hash_reset_token(raw_token):
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_reset_token():
    return secrets.token_urlsafe(24)
