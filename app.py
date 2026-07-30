from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
import pandas as pd
import os
from src.ingest import load_manual
from src.merge import merge_attendance
from src.report import generate_report
from src.emailer import send_gicc_report
from src.logger import logger

app = Flask(__name__)
app.secret_key = "attendance_system_secret"

UPLOAD_FOLDER = "data/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

EMPLOYEES_PATH = "data/employees.csv"
EXCEL_OUTPUT = "output/attendance_report.xlsx"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    keka_file = request.files.get("keka_file")
    facerec_file = request.files.get("facerec_file")

    if not keka_file or not facerec_file:
        return jsonify({"error": "Please upload both files."}), 400

    keka_ext = os.path.splitext(keka_file.filename)[1]
    facerec_ext = os.path.splitext(facerec_file.filename)[1]

    keka_path = os.path.join(UPLOAD_FOLDER, f"keka_upload{keka_ext}")
    facerec_path = os.path.join(UPLOAD_FOLDER, f"facerec_upload{facerec_ext}")

    keka_file.save(keka_path)
    facerec_file.save(facerec_path)

    session["keka_path"] = keka_path
    session["facerec_path"] = facerec_path

    try:
        keka, facerec, employees = load_manual(keka_path, facerec_path, EMPLOYEES_PATH)
        result = merge_attendance(keka, facerec, employees)
        generate_report(result, EXCEL_OUTPUT)

        status_counts = result["status"].value_counts().to_dict()

        dept_summary = []
        for dept in sorted(result["department"].dropna().unique()):
            dept_df = result[result["department"] == dept]
            dept_summary.append({
                "department": dept,
                "total": int(dept_df["employee_id"].nunique()),
                "present": int((dept_df["status"] == "PRESENT").sum()),
                "late": int((dept_df["status"] == "LATE").sum()),
                "absent": int((dept_df["status"] == "ABSENT").sum()),
                "not_in_office": int((dept_df["status"] == "NOT IN OFFICE").sum()),
                "anomaly": int((dept_df["status"] == "ANOMALY").sum()),
            })

        managers = sorted(result["manager"].dropna().unique().tolist())
        departments = sorted(result["department"].dropna().unique().tolist())

        employees_data = result[[
            "employee_id", "name", "department", "manager",
            "shift", "status", "login_time", "logout_time",
            "first_scan", "last_scan", "early_exit", "date"
        ]].fillna("—").to_dict(orient="records")

        return jsonify({
            "success": True,
            "status_counts": status_counts,
            "dept_summary": dept_summary,
            "managers": managers,
            "departments": departments,
            "employees": employees_data,
            "date": str(result["date"].iloc[0]) if len(result) > 0 else "—",
            "total": len(result)
        })

    except Exception as e:
        logger.error(f"Processing failed: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/send_emails", methods=["POST"])
def send_emails():
    data = request.json
    report_type = data.get("report_type", "evening")

    keka_path = session.get("keka_path")
    facerec_path = session.get("facerec_path")

    if not keka_path or not facerec_path:
        return jsonify({"error": "No files uploaded yet."}), 400

    try:
        keka, facerec, employees = load_manual(keka_path, facerec_path, EMPLOYEES_PATH)
        result = merge_attendance(keka, facerec, employees)

        if report_type == "gicc":
            # Send only the GICC department table, no manager emails
            from src.emailer import send_email_no_attachment, build_gicc_body
            date = result["date"].iloc[0] if len(result) > 0 else "today"
            body = build_gicc_body(result, date, "evening")
            subject = f"Attendance Summary - GICC Team - {date}"
            from src.emailer import GICC_RECIPIENTS
            send_email_no_attachment(GICC_RECIPIENTS, subject, body)
        else:
            send_gicc_report(result, EXCEL_OUTPUT, report_type)

        return jsonify({"success": True})
    except Exception as e:
        logger.error(f"Email sending failed: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/download")
def download():
    return send_file(EXCEL_OUTPUT, as_attachment=True, download_name="attendance_report.xlsx")


if __name__ == "__main__":
    app.run(debug=True)