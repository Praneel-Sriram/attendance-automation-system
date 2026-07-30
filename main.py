import sys
from src.ingest import load_data
from src.merge import merge_attendance
from src.report import generate_report
from src.emailer import send_manager_reports, send_ceo_summary
from src.logger import logger
from config import KEKA_CONFIG
from datetime import date


# ─── Configuration ───────────────────────────────────────────────
MODE = "manual"  # Switch to "api" once Keka API credentials are available

DATA_DIR = "data/"
OUTPUT_DIR = "output/"

KEKA_PATH = DATA_DIR + "keka_attendance.xlsx"# Replace with real file/API once available
FACEREC_PATH = DATA_DIR + "biometric.xlsx"         # Replace with real file/API once available
EMPLOYEES_PATH = DATA_DIR + "employees.csv"

EXCEL_OUTPUT = OUTPUT_DIR + "attendance_report.xlsx"


# ─── Main Pipeline ───────────────────────────────────────────────
def run():
    logger.info("=== Attendance Automation System — Run Started ===")

    # Set today's date dynamically
    KEKA_CONFIG["date"] = date.today().strftime("%Y-%m-%d")
    logger.info(f"Running in {MODE} mode for date: {KEKA_CONFIG['date']}")  

    # Step 1: Load data
    keka, facerec, employees = load_data(
        mode=MODE,
        keka_path=KEKA_PATH,
        facerec_path=FACEREC_PATH,
        employees_path=EMPLOYEES_PATH,
        keka_config=KEKA_CONFIG
    )

    # Step 2: Merge and calculate attendance
    logger.info("Merging attendance data and calculating statuses...")
    result = merge_attendance(keka, facerec, employees)
    logger.info(f"Attendance calculated for {len(result)} employee-day records")

    # Step 3: Generate Excel report
    logger.info("Generating Excel report...")
    generate_report(result, EXCEL_OUTPUT)

    # Step 4: Send manager reports
    logger.info("Sending manager reports...")
    send_manager_reports(result, EXCEL_OUTPUT)

    # Step 5: Send CEO summary
    logger.info("Sending CEO department summary...")
    send_ceo_summary(result, EXCEL_OUTPUT)

    logger.info("=== Run Completed Successfully ===")



if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        sys.exit(1)
