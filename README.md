# Attendance Automation System
### Nirmaan Organisation — HR Automation Project

A Python-based automation tool that processes daily employee attendance data from Keka and a biometric door-scan system, generates Excel reports, and emails them to managers and the GICC team automatically. Also includes a web dashboard for manual file uploads.

---

## What This System Does

- Reads attendance data from Keka (login/logout) and biometric door-scan exports (entry/exit)
- Cross-references both sources and assigns each employee a daily status:
  - **PRESENT** — arrived within the shift's grace period (15 minutes)
  - **LATE** — arrived after the grace period
  - **ABSENT** — no record in either system
  - **NOT IN OFFICE** — Keka login exists but no physical door scan (remote/off-site)
  - **ANOMALY** — door scan exists but no Keka login
- Generates a formatted Excel report for each manager's team
- Sends each manager their team's Excel report via email
- Sends the GICC team a department-wise attendance summary table (no attachment)
- Supports Morning and Evening report modes
- Provides a web dashboard for HR to upload files and trigger reports manually

---

## Project Structure

```
attendance_system/
│
├── data/                        # Input data files
│   ├── employees.csv            # Employee shift mappings (ID → shift)
│   └── uploads/                 # Temporary upload folder (auto-created)
│
├── output/                      # Generated outputs
│   ├── attendance_report.xlsx   # Master Excel report
│   └── logs/                    # Timestamped run logs
│
├── src/                         # Core application modules
│   ├── ingest.py                # Data loading (manual upload or API)
│   ├── merge.py                 # Attendance logic and status detection
│   ├── report.py                # Excel report generation
│   ├── emailer.py               # Email sending (manager + GICC reports)
│   └── logger.py                # Shared logging setup
│
├── templates/
│   └── index.html               # Web dashboard HTML
│
├── app.py                       # Flask web application entry point
├── main.py                      # Command-line pipeline entry point
├── config.py                    # Email and API credentials (never share)
├── config.example.py            # Template for config.py
├── shift_config.py              # Shift timings and grace period
├── run_attendance.sh            # Shell script for scheduler
├── SCHEDULER_SETUP.md           # How to set up automated scheduling
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

---

## Setup Instructions

### 1. Prerequisites

- Python 3.9 or higher
- pip (comes with Python)

### 2. Clone or copy the project folder to the server/machine

### 3. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Set up your config file

Copy `config.example.py` to `config.py` and fill in real values:

```bash
cp config.example.py config.py
```

Edit `config.py`:

```python
EMAIL_CONFIG = {
    "smtp_server": "smtp.office365.com",   # or smtp.gmail.com
    "smtp_port": 587,
    "sender_email": "your-sender@nirmaan.org",
    "app_password": "your-app-password-here"
}

KEKA_CONFIG = {
    "base_url": "https://nirmaan.keka.com/api/v1",  # confirm with IT
    "api_key": "your-keka-api-key-here",
    "date": ""  # auto-set at runtime
}

HR_CREDENTIALS = {
    "username": "hr_admin",
    "password": "your-password-here"
}
```

### 6. Update recipient emails in `src/emailer.py`

Replace `TEST_RECIPIENTS` and `GICC_RECIPIENTS` with real email addresses:

```python
TEST_RECIPIENTS = ["manager@nirmaan.org"]
GICC_RECIPIENTS = ["gicc@nirmaan.org"]
```

### 7. Confirm shift timings in `shift_config.py`

```python
SHIFT_TIMES = {
    "9:00 AM to 6:00 PM":  {"start": "09:00", "end": "18:00"},
    "10:00 AM to 7:00 PM": {"start": "10:00", "end": "19:00"},
    "8:00 AM to 5:00 PM":  {"start": "08:00", "end": "17:00"},
}
BUFFER_MINUTES = 15
```

---

## Running the System

### Web Dashboard (Manual Upload Mode)

Start the Flask web app:

```bash
source venv/bin/activate
python3 app.py
```

Open a browser and go to: `http://127.0.0.1:5000` (local development)
or `http://<server-ip>:5000` (when deployed on an office machine — ask IT for the IP address)

**How to use:**
1. Click **Upload Keka** — select the Keka attendance Excel export for the day
2. Click **Upload Face Rec** — select the biometric/door-scan Excel export
3. Click **Process →** — the system merges both files and shows the attendance dashboard
4. Review the summary cards and employee table
5. Click **Send Report** — choose Morning (login details) or Evening (full day)
6. The system sends the GICC department table email and per-manager Excel emails
7. Click **Download Report** to save the Excel locally

### Command-Line (Automated Mode)

```bash
source venv/bin/activate
python3 main.py
```

Reads from `data/` folder directly and runs the full pipeline.

---

## Email Behaviour

| Email | Recipient | Content | Attachment |
|---|---|---|---|
| GICC Report | GICC group email | Department-wise attendance table | None |
| Manager Report | Each reporting manager | Short intro message | Team Excel sheet |

**Morning Report** — shows who has arrived and who hasn't logged in yet.  
**Evening Report** — shows full day final statuses for all employees.

---

## Input File Formats

### Keka Attendance Export (.xlsx)

Required columns:
```
Employee Number | Employee Name | Department | Reporting Manager | Date | In Time | Business Unit
```

### Biometric Export (.xlsx)

Expected structure (row 0 is a sub-header, actual data starts row 1):
```
SrNo | User ID | Name | <Date>First Punch | <Date>Last Punch | <Date>Work Hours
```

> If the biometric file is in `.xls` format, open it in Excel and save as `.xlsx` before uploading.

---

## Automating Daily Runs

See `SCHEDULER_SETUP.md` for full instructions. Quick version for Linux/Mac:

```bash
chmod +x run_attendance.sh
crontab -e
```

Add these two lines (adjust times as needed):
```
0 10 * * * /path/to/attendance_system/run_attendance.sh >> /path/to/attendance_system/output/logs/cron.log 2>&1
0 18 * * * /path/to/attendance_system/run_attendance.sh >> /path/to/attendance_system/output/logs/cron.log 2>&1
```

---

## Keka API Integration (When Ready)

The API integration is built and ready. Once credentials are available:

1. Fill in `KEKA_CONFIG` in `config.py` with the real base URL and API key
2. Open `src/ingest.py` and complete the three `# TODO` sections in `load_from_api`
3. Change `MODE = "manual"` to `MODE = "api"` in `main.py`

No other files need to change.

---

## Viewing Logs

Every run writes to `output/logs/attendance_system.log`:

```bash
cat output/logs/attendance_system.log
```

A successful run looks like:
```
[INFO] === Attendance Automation System — Run Started ===
[INFO] Loaded Keka data: 142 rows
[INFO] Loaded biometric data: 165 rows
[INFO] Attendance calculated for 142 employee-day records
[INFO] GICC morning report sent
[INFO] Manager report sent for Garidi Shanth Kumar
...
[INFO] === Run Completed Successfully ===
```

---

## Known Limitations

- **WFH days** — employees working from home show as NOT IN OFFICE since no door scan is recorded. WFH approval data is not currently integrated.
- **Mid-month joiners** — new employees show as ABSENT for dates before their joining date.
- **Manager emails** — currently routed to test addresses. Update `TEST_RECIPIENTS` in `emailer.py` with real manager emails when available. Ideally, add a `manager_email` column to the employee data from Keka.
- **Biometric file format** — must be `.xlsx`. Convert from `.xls` in Excel before uploading.
- **Single day only** — the system processes one day at a time based on the uploaded files.

---

## Security Notes

- `config.py` contains credentials — **never commit it to git or share it over email**
- Use `config.example.py` as the template when setting up on a new machine
- The `venv/` folder should not be transferred — recreate it using `pip install -r requirements.txt`
- Rotate the app password if it is ever accidentally exposed

## Recommended Deployment (for IT)

The web dashboard is a standard Flask application and can be deployed to any 
Python-compatible hosting platform. Recommended options:

- Railway (railway.app) — free tier available, supports Flask directly
- Render (render.com) — free tier available, easy GitHub integration  
- Internal office server — run `python3 app.py` on a dedicated machine,
  accessible on the local network via http://<machine-ip>:5000

Before deploying to any cloud platform, ensure:
1. config.py credentials are set as environment variables, not hardcoded
2. Company SMTP details replace the current test Gmail in config.py
3. Real manager and GICC email addresses are set in emailer.py
4. A persistent file storage solution is configured for uploaded Excel files

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| pandas | 3.0.3 | Data processing and merging |
| openpyxl | 3.1.5 | Excel file generation and formatting |
| flask | 3.1.1 | Web dashboard |
| requests | 2.32.3 | Keka API calls (when integrated) |
| python-dateutil | 2.9.0 | Date parsing |

---

## Contact / Handoff

Built by: Praneel Sriram (PS Intern, Nirmaan Organisation, May–July 2026)  
For questions on setup or API integration, refer to `SCHEDULER_SETUP.md` and the inline `# TODO` comments in `src/ingest.py`.


