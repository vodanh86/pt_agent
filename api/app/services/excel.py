from datetime import date
from typing import List
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
import io

YELLOW = PatternFill("solid", fgColor="FFC000")
RED = PatternFill("solid", fgColor="FF0000")
GREEN = PatternFill("solid", fgColor="92D050")
WHITE = PatternFill("solid", fgColor="FFFFFF")

HEADERS = ["Khách", "Before/After", "Giáo án", "Chăm sóc", "Clip tốt", "Clip cải thiện", "Bữa ăn", "Điểm HL"]


def _status_fill(done: bool, missed_days: int) -> PatternFill:
    if done:
        return GREEN
    if missed_days >= 7:
        return RED
    if missed_days >= 3:
        return YELLOW
    return WHITE


def build_report(rows: List[dict], report_date: date) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Báo cáo {report_date}"

    # Header row
    for col, header in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center")

    for row_idx, row in enumerate(rows, 2):
        ws.cell(row=row_idx, column=1, value=row["name"])

        fields = ["before_after", "workout_plan", "daily_care", "good_clip", "improve_clip", "meal_reaction"]
        for col_idx, field in enumerate(fields, 2):
            done = row.get(field, False)
            missed = row.get(f"{field}_missed_days", 0)
            cell = ws.cell(row=row_idx, column=col_idx, value="✅" if done else "❌")
            cell.fill = _status_fill(done, missed)
            cell.alignment = Alignment(horizontal="center")

        score = row.get("score", 0)
        score_cell = ws.cell(row=row_idx, column=8, value=round(score, 1))
        score_cell.alignment = Alignment(horizontal="center")
        if score < 60:
            score_cell.fill = RED
            score_cell.font = Font(bold=True, color="FFFFFF")

    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = max(max_len + 2, 12)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()
