import pandas as pd
from datetime import datetime, timedelta
from shift_config import SHIFT_TIMES, BUFFER_MINUTES


def merge_attendance(keka, facerec, employees):
    # Merge keka with biometric on employee_id and date
    merged = pd.merge(
        keka,
        facerec[["employee_id", "date", "first_scan", "last_scan"]],
        on=["employee_id", "date"],
        how="left"
    )

    # Merge with employee master for shift info
    merged = pd.merge(
        merged,
        employees[["employee_id", "shift"]],
        on="employee_id",
        how="left"
    )
    merged["shift"] = merged["shift"].fillna("9:00 AM to 6:00 PM")

    def get_status(row):
        has_keka = pd.notna(row.get("login_time")) and str(row.get("login_time")) not in ["nan", "None", ""]
        has_face = pd.notna(row.get("first_scan")) and str(row.get("first_scan")) not in ["nan", "None", ""]

        if not has_keka and not has_face:
            return "ABSENT"

        if not has_face:
            return "NOT IN OFFICE"

        if has_face and not has_keka:
            return "ANOMALY"

        fmt = "%H:%M"
        shift_start_str = SHIFT_TIMES.get(row.get("shift", ""), {}).get("start")

        if shift_start_str:
            try:
                shift_start = datetime.strptime(shift_start_str, fmt)
                buffer = shift_start + timedelta(minutes=BUFFER_MINUTES)
                scan = datetime.strptime(str(row["first_scan"])[:5], fmt)
                return "PRESENT" if scan <= buffer else "LATE"
            except Exception:
                return "PRESENT"

        return "PRESENT"

    merged["status"] = merged.apply(get_status, axis=1)

    def is_early_exit(row):
        if pd.isna(row.get("last_scan")) or str(row.get("last_scan")) in ["nan", "None", ""]:
            return "N/A"
        shift_end = SHIFT_TIMES.get(row.get("shift", ""), {}).get("end")
        if not shift_end:
            return "N/A"
        try:
            end = datetime.strptime(shift_end, "%H:%M")
            last = datetime.strptime(str(row["last_scan"])[:5], "%H:%M")
            return "YES" if last < end else "NO"
        except Exception:
            return "N/A"

    merged["early_exit"] = merged.apply(is_early_exit, axis=1)

    return merged