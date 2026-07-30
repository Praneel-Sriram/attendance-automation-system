import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

from config import EMAIL_CONFIG
from src.logger import logger

# TEMPORARY: all emails go here until real addresses are configured
TEST_RECIPIENTS = [ "manager-email@organisation.org" ]

# GICC group email — update when real address is available
GICC_RECIPIENTS = [ "gicc-group-email@organisation.org" ]


def send_gicc_report(merged_df, excel_path, report_type="evening"):
    """
    Sends two things when HR triggers a report:
    1. GICC email — department table in body, NO attachment
    2. Per-manager emails — team Excel attached, simple body
    """
    date = merged_df["date"].iloc[0] if len(merged_df) > 0 else "today"

    # 1. Send GICC department table email
    gicc_subject = f"{'Morning' if report_type == 'morning' else 'Evening'} Attendance Report - GICC Team - {date}"
    gicc_body = build_gicc_body(merged_df, date, report_type)
    try:
        send_email_no_attachment(GICC_RECIPIENTS, gicc_subject, gicc_body)
        logger.info(f"GICC {report_type} report sent")
    except Exception as e:
        logger.error(f"Failed to send GICC report: {e}")

    # 2. Send per-manager emails with Excel attachment
    send_manager_emails(merged_df, report_type, date)


def build_gicc_body(merged_df, date, report_type="evening"):
    departments = merged_df["department"].dropna().unique()
    rows = []
    for dept in sorted(departments):
        dept_df = merged_df[merged_df["department"] == dept]
        employee_count = dept_df["employee_id"].nunique()
        if report_type == "morning":
            login_missed = int((dept_df["login_time"].isna() | (dept_df["login_time"] == "—")).sum())
        else:
            login_missed = int((dept_df["status"] == "NOT IN OFFICE").sum())
        rows.append((dept, employee_count, login_missed))

    total_emp = sum(r[1] for r in rows)
    total_missed = sum(r[2] for r in rows)

    # Build HTML table rows
    table_rows = ""
    for dept, count, missed in rows:
        missed_str = str(missed) if missed > 0 else ""
        table_rows += f"""
        <tr>
            <td style="padding:10px 16px; border:1px solid #e5e7eb; font-size:13px;">{dept}</td>
            <td style="padding:10px 16px; border:1px solid #e5e7eb; font-size:13px; text-align:center;">{count}</td>
            <td style="padding:10px 16px; border:1px solid #e5e7eb; font-size:13px; text-align:center; color:{'#ef4444' if missed > 0 else '#374151'}; font-weight:{'600' if missed > 0 else '400'};">{missed_str}</td>
        </tr>"""

    html = f"""
    <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; color:#1a1a2e; max-width:600px;">
        <p style="margin-bottom:12px;">Dear Team,</p>
        <p style="margin-bottom:12px;">Please find the KEKA login attendance tracker for the GICC team for today, <strong>{date}</strong>.</p>
        <p style="margin-bottom:24px;">We request all team members to ensure proper clock-in and clock-out entries in KEKA on a daily basis to maintain accurate attendance records and support payroll processing.</p>

        <table style="width:100%; border-collapse:collapse; margin-bottom:24px;">
            <thead>
                <tr style="background:#1a1a2e;">
                    <th style="padding:12px 16px; text-align:left; color:white; font-size:13px; font-weight:600; border:1px solid #1a1a2e;">Department</th>
                    <th style="padding:12px 16px; text-align:center; color:white; font-size:13px; font-weight:600; border:1px solid #1a1a2e;">Employee Count</th>
                    <th style="padding:12px 16px; text-align:center; color:white; font-size:13px; font-weight:600; border:1px solid #1a1a2e;">Login Missed</th>
                </tr>
            </thead>
            <tbody>
                {table_rows}
                <tr style="background:#f8f9ff;">
                    <td style="padding:10px 16px; border:1px solid #e5e7eb; font-size:13px; font-weight:700;">Grand Total</td>
                    <td style="padding:10px 16px; border:1px solid #e5e7eb; font-size:13px; font-weight:700; text-align:center;">{total_emp}</td>
                    <td style="padding:10px 16px; border:1px solid #e5e7eb; font-size:13px; font-weight:700; text-align:center; color:#ef4444;">{total_missed}</td>
                </tr>
            </tbody>
        </table>

        <p style="margin-bottom:4px;">Regards,</p>
        <p style="font-weight:600;">Attendance Automation System</p>
    </div>
    """
    return html


def send_manager_emails(merged_df, report_type, date):
    """Sends one email per manager with their team's Excel attached."""
    from src.report import generate_manager_report

    managers = merged_df["manager"].dropna().unique()
    managers = [m for m in managers if str(m) not in ["nan", "TBD", ""]]

    for manager in managers:
        team_df = merged_df[merged_df["manager"] == manager].copy()
        if len(team_df) == 0:
            continue

        # Generate a temp Excel for this manager's team
        safe_name = str(manager).replace(" ", "_").replace("/", "_")
        temp_path = f"output/manager_{safe_name}.xlsx"
        generate_manager_report(team_df, temp_path)

        subject = f"{'Morning' if report_type == 'morning' else 'Evening'} Attendance Report - {manager}'s Team - {date}"
        body = build_manager_body(manager, team_df, date, report_type)

        try:
            # Send to test recipients with manager name in subject for verification
            send_email_with_attachment(TEST_RECIPIENTS, subject, body, temp_path)
            logger.info(f"Manager report sent for {manager}")
        except Exception as e:
            logger.error(f"Failed to send report for {manager}: {e}")

        # Clean up temp file
        try:
            os.remove(temp_path)
        except Exception:
            pass


def build_manager_body(manager, team_df, date, report_type):
    report_label = "Morning" if report_type == "morning" else "Evening"
    body = f"Hi {manager},\n\n"
    body += f"Please find the {report_label} attendance report for your team for {date}.\n\n"
    body += (
        "We request all team members to ensure proper clock-in and clock-out entries "
        "in KEKA on a daily basis to maintain accurate attendance records and "
        "support payroll processing.\n\n"
    )
    body += "Please refer to the attached Excel sheet for your team's details.\n\n"
    body += "Regards,\nAttendance Automation System"
    return body


def send_email_no_attachment(to_addresses, subject, body):
    msg = MIMEMultipart("alternative")
    msg["From"] = EMAIL_CONFIG["sender_email"]
    msg["To"] = ", ".join(to_addresses)
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "html"))

    with smtplib.SMTP(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"]) as server:
        server.starttls()
        server.login(EMAIL_CONFIG["sender_email"], EMAIL_CONFIG["app_password"])
        server.sendmail(EMAIL_CONFIG["sender_email"], to_addresses, msg.as_string())


def send_email_with_attachment(to_addresses, subject, body, attachment_path):
    """Sends email with Excel attachment."""
    msg = MIMEMultipart()
    msg["From"] = EMAIL_CONFIG["sender_email"]
    msg["To"] = ", ".join(to_addresses)
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    with open(attachment_path, "rb") as f:
        attachment = MIMEApplication(f.read(), _subtype="xlsx")
        attachment.add_header(
            "Content-Disposition", "attachment",
            filename=attachment_path.split("/")[-1]
        )
        msg.attach(attachment)

    with smtplib.SMTP(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"]) as server:
        server.starttls()
        server.login(EMAIL_CONFIG["sender_email"], EMAIL_CONFIG["app_password"])
        server.sendmail(EMAIL_CONFIG["sender_email"], to_addresses, msg.as_string())


# Keep for backward compatibility
def send_email(to_addresses, subject, body, attachment_path):
    send_email_with_attachment(to_addresses, subject, body, attachment_path)


def build_email_body(manager, team_df):
    date = team_df["date"].iloc[0] if len(team_df) > 0 else "today"
    return build_manager_body(manager, team_df, date, "evening")


def send_manager_reports(merged_df, excel_path):
    send_manager_emails(merged_df, "evening", merged_df["date"].iloc[0])


def send_ceo_summary(merged_df, excel_path):
    date = merged_df["date"].iloc[0] if len(merged_df) > 0 else "today"
    body = build_gicc_body(merged_df, date, "evening")
    subject = f"Daily Department Summary - {date}"
    send_email_no_attachment([TEST_RECIPIENTS[0]], subject, body)