import pandas as pd
from src.logger import logger


def generate_report(merged_df, output_path):
    report_cols = [
        "employee_id", "name", "department", "manager",
        "shift", "date", "login_time", "first_scan",
        "last_scan", "status", "early_exit"
    ]
    available_cols = [c for c in report_cols if c in merged_df.columns]
    df = merged_df[available_cols].copy()

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="All Employees", index=False)

    logger.info(f"Report saved to {output_path}")


def generate_manager_report(team_df, output_path):
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    report_cols = [
        "employee_id", "name", "department", "shift",
        "date", "login_time", "first_scan", "last_scan",
        "status", "early_exit"
    ]
    available_cols = [c for c in report_cols if c in team_df.columns]
    df = team_df[available_cols].copy()

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Team Attendance", index=False)
        ws = writer.sheets["Team Attendance"]

        # Header formatting
        header_fill = PatternFill(start_color="1a1a2e", end_color="1a1a2e", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for col_num, col in enumerate(available_cols, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_align

        # Row formatting
        status_colors = {
            "PRESENT": "dcfce7",
            "LATE": "fef3c7",
            "ABSENT": "fee2e2",
            "NOT IN OFFICE": "ede9fe",
            "ANOMALY": "ffedd5"
        }

        status_col = available_cols.index("status") + 1 if "status" in available_cols else None

        for row_num in range(2, len(df) + 2):
            for col_num in range(1, len(available_cols) + 1):
                cell = ws.cell(row=row_num, column=col_num)
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = Border(
                    left=Side(style="thin", color="e5e7eb"),
                    right=Side(style="thin", color="e5e7eb"),
                    top=Side(style="thin", color="e5e7eb"),
                    bottom=Side(style="thin", color="e5e7eb")
                )

            # Color status cell
            if status_col:
                status_cell = ws.cell(row=row_num, column=status_col)
                status_val = str(status_cell.value)
                color = status_colors.get(status_val, "FFFFFF")
                status_cell.fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

        # Set column widths
        col_widths = {
            "employee_id": 12, "name": 25, "department": 30,
            "shift": 20, "date": 14, "login_time": 14,
            "first_scan": 14, "last_scan": 14,
            "status": 18, "early_exit": 12
        }
        for col_num, col in enumerate(available_cols, 1):
            ws.column_dimensions[get_column_letter(col_num)].width = col_widths.get(col, 15)

        # Row height
        ws.row_dimensions[1].height = 30
        for row_num in range(2, len(df) + 2):
            ws.row_dimensions[row_num].height = 20

    logger.info(f"Manager report saved to {output_path}")