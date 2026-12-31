import os
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DSB_DB_PATH", os.path.join(BASE_DIR, "governance.db"))
UPLOAD_DIR = os.environ.get("DSB_UPLOAD_DIR", os.path.join(BASE_DIR, "uploads"))
SECRET_KEY_FILE = os.path.join(BASE_DIR, ".secret_key")


def get_or_create_secret_key():
    env_key = os.environ.get("DSB_SECRET_KEY")
    if env_key:
        return env_key
    if os.path.exists(SECRET_KEY_FILE):
        with open(SECRET_KEY_FILE, "r", encoding="utf-8") as fh:
            key = fh.read().strip()
            if key:
                return key
    key = secrets.token_hex(32)
    try:
        with open(SECRET_KEY_FILE, "w", encoding="utf-8") as fh:
            fh.write(key)
    except OSError as exc:
        if os.environ.get("NETLIFY"):
            raise RuntimeError(
                "Set DSB_SECRET_KEY in Netlify environment variables."
            ) from exc
        raise
    return key


SECRET_KEY = get_or_create_secret_key()

ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB per file
MAX_IMAGES_PER_COMPLAINT = 5

CATEGORIES = {
    "Waste Management": [
        "Garbage Not Collected",
        "Overflowing Dustbin",
        "Garbage Dumping in Public Places",
        "Improper Waste Disposal",
        "Other Waste-Related Issues",
    ],
    "Road Maintenance": [
        "Potholes",
        "Damaged Roads",
        "Broken Footpaths",
        "Waterlogging",
        "Damaged Drainage",
        "Other Road-Related Issues",
    ],
}

VALID_STATUSES = [
    "Submitted",
    "Under Review",
    "Assigned",
    "In Progress",
    "Resolved",
    "Rejected",
]

VALID_PRIORITIES = ["Low", "Medium", "High", "Urgent"]

DEPARTMENTS_SEED = [
    (
        "Chikkamagaluru Municipality – Waste Management Wing",
        "Handles urban garbage collection, overflowing public bins, illegal dumping, and solid waste disposal across CMC/TMC/TP limits.",
    ),
    (
        "Chikkamagaluru Zilla Panchayath – Rural Sanitation & Waste",
        "Handles rural waste collection, Gram Panchayath sanitation, and public dumping across Chikkamagaluru Zilla Panchayath.",
    ),
    (
        "Chikkamagaluru Road Maintenance & Engineering Wing",
        "Handles pothole repairs, road resurfacing, broken footpaths, and street hazard clearance across Chikkamagaluru District.",
    ),
    (
        "Drainage and Stormwater Sanitation Wing",
        "Handles blocked storm drains, waterlogging mitigation, and drainage repairs across Municipality and Zilla Panchayath areas.",
    ),
]

DISTRICT_NAME = "Chikkamagaluru"
STATE_NAME = "Karnataka"

LOCAL_BODY_TYPES = [
    "Municipality (CMC / TMC / TP)",
    "Zilla Panchayath (Gram Panchayath)",
]

CHIKKAMAGALURU_TALUKS = [
    "Chikkamagaluru",
    "Kadur",
    "Tarikere",
    "Mudigere",
    "Koppa",
    "Sringeri",
    "Narasimharajapura (N.R. Pura)",
    "Ajjampura",
    "Kalasa",
]

# Geographic bounding box covering Chikkamagaluru District, Karnataka
CHIKKAMAGALURU_BOUNDS = {
    "min_lat": 12.85,
    "max_lat": 14.00,
    "min_lng": 75.10,
    "max_lng": 76.45,
}

# Optional comma-separated allowlist of specific authorized administrator emails
AUTHORIZED_ADMIN_EMAILS = {
    e.strip().lower()
    for e in os.environ.get("DSB_AUTHORIZED_ADMINS", "").split(",")
    if e.strip()
}
