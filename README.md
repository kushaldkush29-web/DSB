# Digital Suggestion Box for Local Governance
## Smart Waste Management and Road Maintenance System

A full-stack civic issue reporting, tracking, and municipal resolution platform connecting citizens with local government authorities.

### Tech Stack
- **Backend**: Python 3 + Flask + SQLite (Relational Schema)
- **Frontend**: React.js + Tailwind CSS + Custom Civic Styles + Leaflet (OpenStreetMap)
- **Security**: Werkzeug scrypt/pbkdf2 password hashing, HTTP-only session cookies, CSRF-safe API headers, strict role-based access control, magic-byte image validation, and Admin Activity Logging.

### Project Structure
- `app.py` — Flask application entry point & route registration
- `config.py` — Configuration, allowed uploads, status & department constants
- `database.py` — SQLite schema initialization, connection helper, and seed utilities
- `auth.py` — Citizen & Admin authentication, password reset, and role decorators
- `pdf_export.py` — Pure-Python PDF report generator for downloadable admin reports
- `routes/` — Modular API blueprints (`auth_routes.py`, `complaint_routes.py`, `admin_routes.py`, `public_routes.py`)
- `static/` — React SPA frontend, civic stylesheets, and uploaded evidence photos
- `setup_admin.py` — Secure CLI utility to create or reset an administrator account
- `tests/` — Automated pytest suite covering auth, submissions, uploads, workflows, and security

### Quick Start
1. Ensure Python (Anaconda/Python 3.10+) is installed.
2. Optionally set initial admin credentials or run:
   ```powershell
   C:\Users\admin\anaconda3\python.exe setup_admin.py
   ```
3. Start the server:
   ```powershell
   C:\Users\admin\anaconda3\python.exe app.py
   ```
4. Open `http://127.0.0.1:5000` in your browser.

### Netlify deployment

The repository includes `netlify.toml` and a Python Function adapter for Netlify.
Connect the project to Netlify, then add these environment variables in the
Netlify site settings:

- `DSB_SECRET_KEY` — a long random value used to sign sessions.
- `DSB_AUTHORIZED_ADMINS` — optional comma-separated administrator email allowlist.

Netlify will publish the frontend from `dist/` and route `/api/*` and
`/uploads/*` to the Flask Function. The included config uses `/tmp` for SQLite
and uploaded files because Netlify Functions have an ephemeral filesystem.
Data and uploads can disappear on a cold start or redeploy. For durable
production data, replace the SQLite storage with a persistent database and
object storage before using this deployment for real complaints.
