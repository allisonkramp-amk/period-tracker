from __future__ import annotations

import os
from datetime import date, datetime
from typing import Any

import gspread
import streamlit as st
from google.oauth2.service_account import Credentials

from tracker.schema import PeriodEntry, PeriodEntryIn, SHEET_COLUMNS


def _get_secret(key: str) -> str | None:
    if not hasattr(st, "secrets"):
        return None
    try:
        val = st.secrets[key]  # type: ignore[index]
    except Exception:
        val = None
    if val is None:
        return None
    s = str(val).strip()
    return s if s else None


def _require_secret(key: str) -> str:
    val = _get_secret(key)
    if not val:
        raise RuntimeError(f"Missing required Streamlit secret: {key}")
    return val


def _build_service_account_credentials() -> Credentials:
    private_key = _require_secret("GSPREAD_PRIVATE_KEY")
    private_key = private_key.replace("\\n", "\n").replace("\\r\\n", "\n")

    service_account_info: dict[str, Any] = {
        "type": "service_account",
        "project_id": _require_secret("GSPREAD_PROJECT_ID"),
        "private_key": private_key,
        "client_email": _require_secret("GSPREAD_CLIENT_EMAIL"),
    }
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    return Credentials.from_service_account_info(service_account_info, scopes=scopes)


def _get_worksheet() -> gspread.Worksheet:
    spreadsheet_id = _require_secret("GSPREAD_SPREADSHEET_ID")
    worksheet_name = _require_secret("GSPREAD_WORKSHEET_NAME")

    creds = _build_service_account_credentials()
    client = gspread.authorize(creds)

    spreadsheet = client.open_by_key(spreadsheet_id)
    try:
        return spreadsheet.worksheet(worksheet_name)
    except gspread.WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(title=worksheet_name, rows=1000, cols=len(SHEET_COLUMNS))
        return worksheet


def _ensure_headers(worksheet: gspread.Worksheet) -> None:
    existing = worksheet.get_all_values()
    if not existing:
        worksheet.append_row(SHEET_COLUMNS, value_input_option="USER_ENTERED")
        return

    header = existing[0]
    if header[: len(SHEET_COLUMNS)] != SHEET_COLUMNS:
        worksheet.update("A1", [SHEET_COLUMNS], value_input_option="USER_ENTERED")


def _parse_iso_date(s: str) -> date | None:
    try:
        if "T" in s:
            return datetime.fromisoformat(s).date()
        return date.fromisoformat(s)
    except Exception:
        return None


def _parse_boolish(s: str) -> bool:
    s_norm = (s or "").strip().lower()
    return s_norm in {"true", "1", "yes", "y"}


def _compute_cycle_day(worksheet: gspread.Worksheet, entry_date: date, is_period_day: bool) -> int | None:
    if is_period_day:
        return 1

    values = worksheet.get_all_values()
    if len(values) < 2:
        return None

    header = values[0]
    try:
        idx_entry_date = header.index("entry_date")
        idx_is_period_day = header.index("is_period_day")
    except ValueError:
        return None

    last_period_date: date | None = None
    for row in reversed(values[1:]):
        if idx_is_period_day >= len(row):
            continue
        if _parse_boolish(row[idx_is_period_day]):
            if idx_entry_date < len(row):
                last_period_date = _parse_iso_date(row[idx_entry_date])
            break

    if last_period_date is None:
        return None

    return (entry_date - last_period_date).days + 1


def append_entry_to_google_sheets(*, entry_in: PeriodEntryIn, weather: dict[str, Any]) -> PeriodEntry:
    """
    Append one row to the configured Google Sheet and return the fully built PeriodEntry.
    If Sheets secrets are missing and PERIOD_TRACKER_LOCAL_BACKUP=1, append to local CSV instead.
    """
    weather_source = str(weather.get("weather_source", "auto_web"))
    weather_mapped = weather["weather"]

    entry = PeriodEntry(
        **entry_in.model_dump(),
        weather_source=weather_source,  # type: ignore[arg-type]
        weather=weather_mapped,  # type: ignore[arg-type]
    )

    try:
        worksheet = _get_worksheet()
        _ensure_headers(worksheet)
        entry.cycle_day = _compute_cycle_day(worksheet, entry.entry_date, entry.is_period_day)
        row = entry.to_sheet_row()
        worksheet.append_row(row, value_input_option="USER_ENTERED")
        return entry
    except RuntimeError:
        if os.getenv("PERIOD_TRACKER_LOCAL_BACKUP") != "1":
            raise
        from tracker.storage import append_entry as append_entry_csv

        return append_entry_csv(entry_in=entry_in, weather=weather)
