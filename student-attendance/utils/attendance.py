import pandas as pd
from datetime import datetime
import os


def load_students(csv_path: str = "data/students.csv") -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["roll_number"] = df["roll_number"].astype(int)
    return df


def init_attendance(student_df: pd.DataFrame) -> pd.DataFrame:
    """Create a fresh attendance sheet with all students marked Absent."""
    attendance = student_df.copy()
    attendance["status"] = "Absent"
    attendance["marked_at"] = ""
    return attendance


def mark_present(attendance_df: pd.DataFrame, roll_number: int) -> pd.DataFrame:
    idx = attendance_df[attendance_df["roll_number"] == roll_number].index
    if not idx.empty:
        attendance_df.loc[idx, "status"] = "Present"
        attendance_df.loc[idx, "marked_at"] = datetime.now().strftime("%H:%M:%S")
    return attendance_df


def mark_absent(attendance_df: pd.DataFrame, roll_number: int) -> pd.DataFrame:
    idx = attendance_df[attendance_df["roll_number"] == roll_number].index
    if not idx.empty:
        attendance_df.loc[idx, "status"] = "Absent"
        attendance_df.loc[idx, "marked_at"] = ""
    return attendance_df


def get_summary(attendance_df: pd.DataFrame) -> dict:
    total = len(attendance_df)
    present = (attendance_df["status"] == "Present").sum()
    absent = total - present
    return {
        "total": total,
        "present": present,
        "absent": absent,
        "percentage": round((present / total) * 100, 1) if total > 0 else 0,
    }


def export_to_csv(attendance_df: pd.DataFrame, class_name: str, section: str) -> str:
    os.makedirs("data/exports", exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"data/exports/attendance_{class_name}_{section}_{date_str}.csv"
    attendance_df.to_csv(filename, index=False)
    return filename


def export_to_excel(attendance_df: pd.DataFrame, class_name: str, section: str) -> str:
    os.makedirs("data/exports", exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"data/exports/attendance_{class_name}_{section}_{date_str}.xlsx"
    with pd.ExcelWriter(filename, engine="openpyxl") as writer:
        attendance_df.to_excel(writer, index=False, sheet_name="Attendance")
    return filename
