import os
import sqlite3
import config


def get_db(db_path=None):
    path = db_path or config.DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _ensure_column(cur, table, column, definition):
    cols = {row[1] for row in cur.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db(db_path=None):
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    conn = get_db(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS Users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            mobile TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            address TEXT NOT NULL DEFAULT '',
            role TEXT NOT NULL DEFAULT 'citizen' CHECK(role IN ('citizen', 'admin')),
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS Departments (
            department_id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS Staff (
            staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id INTEGER NOT NULL,
            staff_name TEXT NOT NULL,
            designation TEXT NOT NULL,
            contact_email TEXT NOT NULL,
            FOREIGN KEY (department_id) REFERENCES Departments(department_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS Complaints (
            complaint_id TEXT PRIMARY KEY,
            user_id INTEGER,
            reporter_name TEXT NOT NULL,
            reporter_email TEXT NOT NULL,
            reporter_mobile TEXT NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('Waste Management', 'Road Maintenance')),
            subcategory TEXT NOT NULL,
            description TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            address TEXT NOT NULL,
            area TEXT NOT NULL DEFAULT '',
            street TEXT NOT NULL DEFAULT '',
            landmark TEXT NOT NULL DEFAULT '',
            local_body TEXT NOT NULL DEFAULT 'Municipality (CMC / TMC / TP)',
            taluk TEXT NOT NULL DEFAULT 'Chikkamagaluru',
            district TEXT NOT NULL DEFAULT 'Chikkamagaluru',
            state TEXT NOT NULL DEFAULT 'Karnataka',
            status TEXT NOT NULL DEFAULT 'Submitted'
                CHECK(status IN ('Submitted', 'Under Review', 'Assigned', 'In Progress', 'Resolved', 'Rejected')),
            priority TEXT NOT NULL DEFAULT 'Medium'
                CHECK(priority IN ('Low', 'Medium', 'High', 'Urgent')),
            assigned_department_id INTEGER,
            assigned_staff_id INTEGER,
            expected_completion_date TEXT,
            internal_notes TEXT NOT NULL DEFAULT '',
            resolution_remarks TEXT NOT NULL DEFAULT '',
            rejection_reason TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            resolved_at TEXT,
            FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE SET NULL,
            FOREIGN KEY (assigned_department_id) REFERENCES Departments(department_id) ON DELETE SET NULL,
            FOREIGN KEY (assigned_staff_id) REFERENCES Staff(staff_id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS Complaint_Images (
            image_id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT NOT NULL,
            image_url TEXT NOT NULL,
            image_type TEXT NOT NULL DEFAULT 'citizen'
                CHECK(image_type IN ('citizen', 'resolution', 'feedback')),
            uploaded_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (complaint_id) REFERENCES Complaints(complaint_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS Complaint_Updates (
            update_id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT NOT NULL,
            admin_id INTEGER,
            previous_status TEXT,
            new_status TEXT NOT NULL,
            remarks TEXT NOT NULL DEFAULT '',
            is_internal INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (complaint_id) REFERENCES Complaints(complaint_id) ON DELETE CASCADE,
            FOREIGN KEY (admin_id) REFERENCES Users(user_id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS Feedback (
            feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT NOT NULL UNIQUE,
            user_id INTEGER,
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            resolution_confirmation TEXT NOT NULL CHECK(resolution_confirmation IN ('Yes', 'No')),
            comments TEXT NOT NULL DEFAULT '',
            image_url TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (complaint_id) REFERENCES Complaints(complaint_id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS Notifications (
            notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            complaint_id TEXT,
            message TEXT NOT NULL,
            type TEXT NOT NULL DEFAULT 'info',
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE,
            FOREIGN KEY (complaint_id) REFERENCES Complaints(complaint_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS Admin_Activity_Logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_id INTEGER,
            action TEXT NOT NULL,
            target_type TEXT NOT NULL DEFAULT 'complaint',
            target_id TEXT,
            details TEXT NOT NULL DEFAULT '',
            ip_address TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (admin_id) REFERENCES Users(user_id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS Password_Resets (
            reset_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token_hash TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            used INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_complaints_status ON Complaints(status);
        CREATE INDEX IF NOT EXISTS idx_complaints_category ON Complaints(category);
        CREATE INDEX IF NOT EXISTS idx_complaints_user ON Complaints(user_id);
        CREATE INDEX IF NOT EXISTS idx_notifications_user ON Notifications(user_id, is_read);
        """
    )

    _ensure_column(cur, "Complaints", "local_body", "TEXT NOT NULL DEFAULT 'Municipality (CMC / TMC / TP)'")
    _ensure_column(cur, "Complaints", "taluk", "TEXT NOT NULL DEFAULT 'Chikkamagaluru'")
    _ensure_column(cur, "Complaints", "district", "TEXT NOT NULL DEFAULT 'Chikkamagaluru'")
    _ensure_column(cur, "Complaints", "state", "TEXT NOT NULL DEFAULT 'Karnataka'")

    for dept_name, dept_desc in config.DEPARTMENTS_SEED:
        cur.execute(
            "INSERT OR IGNORE INTO Departments (department_name, description) VALUES (?, ?)",
            (dept_name, dept_desc),
        )

    staff_count = cur.execute("SELECT COUNT(*) FROM Staff").fetchone()[0]
    if staff_count == 0:
        depts = {
            row["department_name"]: row["department_id"]
            for row in cur.execute("SELECT department_id, department_name FROM Departments").fetchall()
        }
        seed_staff = [
            (depts["Chikkamagaluru Municipality – Waste Management Wing"], "Ramesh Gowda", "Senior Sanitary Inspector (CMC)", "ramesh.cmc@chikkamagaluru.gov.in"),
            (depts["Chikkamagaluru Municipality – Waste Management Wing"], "Kavitha Hegde", "Municipal Health Supervisor", "kavitha.cmc@chikkamagaluru.gov.in"),
            (depts["Chikkamagaluru Zilla Panchayath – Rural Sanitation & Waste"], "Manjunath Naik", "ZP Swachh Bharat Coordinator", "manjunath.zp@chikkamagaluru.gov.in"),
            (depts["Chikkamagaluru Road Maintenance & Engineering Wing"], "Prashanth Shetty", "Assistant Executive Engineer (PWD/CMC)", "prashanth.eng@chikkamagaluru.gov.in"),
            (depts["Chikkamagaluru Road Maintenance & Engineering Wing"], "Divya Kulkarni", "Junior Road Safety Engineer", "divya.eng@chikkamagaluru.gov.in"),
            (depts["Drainage and Stormwater Sanitation Wing"], "Suresh Acharya", "Stormwater & Drainage Engineer", "suresh.drain@chikkamagaluru.gov.in"),
        ]
        cur.executemany(
            "INSERT INTO Staff (department_id, staff_name, designation, contact_email) VALUES (?, ?, ?, ?)",
            seed_staff,
        )

    conn.commit()
    conn.close()


def seed_sample_data(db_path=None):
    """No pre-seeded dummy complaints or feedback; dashboard starts clean for real Chikkamagaluru submissions."""
    return
