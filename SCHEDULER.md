# Scheduler Setup Guide

This system is designed to run automatically twice daily — once in the morning
and once in the evening. Follow the instructions below based on the server's
operating system.

---

## On Linux / Mac (using cron)

1. Open the cron editor:
```bash
crontab -e
```

2. Add these two lines (adjust times as needed):
Morning report — runs at 10:00 AM daily
0 10 * * * /path/to/attendance_system/run_attendance.sh >> /path/to/attendance_system/output/logs/cron.log 2>&1
Evening report — runs at 6:00 PM daily
0 18 * * * /path/to/attendance_system/run_attendance.sh >> /path/to/attendance_system/output/logs/cron.log 2>&1.  

3. Replace `/path/to/attendance_system/` with the actual path where the project
is installed on the server. To find this, navigate to the project folder and run:
```bash
pwd
```

4. Make the runner script executable:
```bash
chmod +x /path/to/attendance_system/run_attendance.sh
```

5. Verify the schedule was saved:
```bash
crontab -l
```

---

## On Windows Server (using Task Scheduler)

1. Open **Task Scheduler** from the Start menu
2. Click **Create Basic Task**
3. Name it `Attendance Morning Report` (repeat for evening)
4. Set trigger to **Daily** at your chosen time
5. Set action to **Start a Program**
6. Program: `python`
7. Arguments: `main.py`
8. Start in: `C:\path\to\attendance_system`
9. Click Finish
10. Repeat for the evening report with a different time

---

## Runner Script (run_attendance.sh)

This file already exists in the project root. It activates the virtual
environment and runs the pipeline:

```bash
#!/bin/bash
cd /path/to/attendance_system
source venv/bin/activate
python3 main.py
```

Update the path in this file to match the actual installation path on the server
before setting up the scheduler.

---

## Recommended Run Times

| Report | Suggested Time | Purpose |
|--------|---------------|---------|
| Morning | 10:00 AM | Captures who has arrived and late arrivals for the day so far |
| Evening | 6:30 PM | Full day summary after all shifts have ended |

Times can be adjusted by editing the cron entries or Task Scheduler triggers
without touching any code.

---

## Verifying the Scheduler is Working

Check the cron log after the scheduled time:
```bash
cat /path/to/attendance_system/output/logs/cron.log
```

Or check the main application log:
```bash
cat /path/to/attendance_system/output/logs/attendance_system.log
```

Each successful run will show:  
[INFO] === Attendance Automation System — Run Started ===
...
[INFO] === Run Completed Successfully ===

