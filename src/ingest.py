import re
import pandas as pd
from src.logger import logger


def _find_keka_header_row(keka_path, max_scan_rows=10):
    """
    KEKA exports sometimes include 1-2 title rows above the real header
    (e.g. 'Nirmaan Org', 'Daily Performance - 16-Jul-2026 - 16-Jul-2026').
    Scan the first few rows and find the one that actually contains
    'Employee Number' as a cell value - that's the real header row.
    """
    preview = pd.read_excel(keka_path, header=None, nrows=max_scan_rows)
    for i in range(len(preview)):
        row_values = [str(v).strip() for v in preview.iloc[i].tolist()]
        if "Employee Number" in row_values:
            return i
    # Fallback: assume no title rows (old format)
    return 0


def _parse_punch_time(val):
    if val is None:
        return None
    s = str(val).strip()
    if s in ["nan", "NaN", "", "NaT", "-", "None"]:
        return None
    try:
        f = float(s)
        total_minutes = round(f * 24 * 60)
        h = total_minutes // 60
        m = total_minutes % 60
        return f"{h:02d}:{m:02d}"
    except ValueError:
        pass
    return s[:5] if len(s) >= 5 else s


def _find_day_block(header_row0, target_day, target_month_abbr):
    """
    Biometric exports lay out one 3-column block per day:
    ['SrNo', 'User ID', 'Name', '15Jul Wed', '15Jul Wed2^', '15Jul Wed4^',
     '16Jul Thu', '16Jul Thu2^', '16Jul Thu4^', ...]
    The first cell of each block (e.g. '16Jul Thu') carries the date.
    Returns the starting column index of the block matching target_day/target_month_abbr,
    or None if not found.
    """
    target = f"{int(target_day)}{target_month_abbr}".lower()
    for i in range(3, len(header_row0), 3):
        label = str(header_row0[i])
        m = re.match(r"(\d{1,2})([A-Za-z]{3})", label)
        if m and f"{int(m.group(1))}{m.group(2)}".lower() == target:
            return i
    return None


def load_manual(keka_path, facerec_path, employees_path):
    # ---------- KEKA ----------
    try:
        header_row = _find_keka_header_row(keka_path)
        keka_raw = pd.read_excel(keka_path, header=header_row)
        logger.info(
            f"Loaded Keka data: {len(keka_raw)} rows from {keka_path} "
            f"(header detected at row {header_row})"
        )

        keka = pd.DataFrame()
        keka["employee_id"] = keka_raw["Employee Number"].astype(str).str.strip()
        keka["name"] = keka_raw["Employee Name"].astype(str).str.strip()
        keka["department"] = keka_raw["Department"].astype(str).str.strip()
        keka["manager"] = keka_raw["Reporting Manager"].astype(str).str.strip()
        keka["date"] = pd.to_datetime(keka_raw["Date"], dayfirst=True).dt.strftime("%Y-%m-%d")
        keka["login_time"] = keka_raw["In Time"].astype(str).str.strip()
        keka["login_time"] = keka["login_time"].apply(
            lambda x: None if x in ["nan", "NaN", "", "NaT"] else x
        )
        keka["logout_time"] = None

    except Exception as e:
        logger.error(f"Failed to load Keka file: {e}")
        raise

    # Date we need to pull matching biometric data for
    target_date = pd.to_datetime(keka["date"].iloc[0]) if len(keka) > 0 else pd.Timestamp.today()
    target_day = target_date.day
    target_month_abbr = target_date.strftime("%b")  # e.g. 'Jul'

    # ---------- Biometric / facerec ----------
    try:
        bio_full = pd.read_excel(facerec_path, header=None)
        header_row0 = bio_full.iloc[0].tolist()
        header_row1 = bio_full.iloc[1].tolist()
        data_rows = bio_full.iloc[2:].reset_index(drop=True)

        logger.info(
            f"Loaded biometric data: {len(data_rows)} rows from {facerec_path} "
            f"({(len(header_row0) - 3) // 3} day-block(s) detected)"
        )

        block_start = _find_day_block(header_row0, target_day, target_month_abbr)
        if block_start is None:
            # Fallback to old single-day format (columns 3,4,5 straight after meta cols)
            logger.warning(
                f"No biometric column block matched {target_day}{target_month_abbr}; "
                f"falling back to the first day-block in the file."
            )
            block_start = 3

        facerec = pd.DataFrame()
        facerec["employee_id"] = data_rows[1].astype(str).str.strip()  # 'User ID' column
        facerec["first_scan"] = data_rows[block_start].apply(_parse_punch_time)
        facerec["last_scan"] = data_rows[block_start + 1].apply(_parse_punch_time)
        facerec["scan_time"] = facerec["first_scan"]
        facerec["date"] = target_date.strftime("%Y-%m-%d")

        facerec = facerec[~facerec["employee_id"].isin(["nan", "NaN", "", "None"])]

    except Exception as e:
        logger.error(f"Failed to load biometric file: {e}")
        raise

    # Build employee master from Keka directly
    employees = keka[["employee_id", "name", "department", "manager"]].drop_duplicates(subset=["employee_id"])

    try:
        shifts_df = pd.read_csv(employees_path)[["employee_id", "shift"]]
        shifts_df["employee_id"] = shifts_df["employee_id"].astype(str).str.strip()
        employees = employees.merge(shifts_df, on="employee_id", how="left")
        employees["shift"] = employees["shift"].fillna("9:00 AM to 6:00 PM")
    except Exception:
        employees["shift"] = "9:00 AM to 6:00 PM"
        logger.warning("Could not load shift data, defaulting to 9:00 AM to 6:00 PM")

    logger.info(f"Employee master built: {len(employees)} employees from Keka data")

    return keka, facerec, employees


def load_from_api(keka_config, employees_path):
    raise NotImplementedError(
        "API mode not yet implemented. Use mode='manual' until credentials are available."
    )


def load_data(mode, **kwargs):
    if mode == "manual":
        return load_manual(
            kwargs["keka_path"],
            kwargs["facerec_path"],
            kwargs["employees_path"]
        )
    elif mode == "api":
        return load_from_api(
            kwargs["keka_config"],
            kwargs["employees_path"]
        )
    else:
        logger.error(f"Unknown mode: {mode}")
        raise ValueError(f"Unknown mode: {mode}. Use 'manual' or 'api'.")