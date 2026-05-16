from __future__ import annotations

import csv
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any

from tracker.schema import PeriodEntry, PeriodEntryIn, SHEET_COLUMNS


def _default_csv_path() -> Path:
    return Path(__file__).resolve().parent.parent / "period_entries.csv"


def _csv_path() -> Path:
    override = os.getenv("PERIOD_TRACKER_CSV_PATH", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return _default_csv_path()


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


def _compute_cycle_day_from_csv(csv_path: Path, entry_date: date, is_period_day: bool) -> int | None:
    if is_period_day:
        return 1

    if not csv_path.exists():
        return None

    try:
        with csv_path.open("r", newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
    except Exception:
        return None

    if len(rows) < 2:
        return None

    header = rows[0]
    try:
        idx_entry_date = header.index("entry_date")
        idx_is_period_day = header.index("is_period_day")
    except ValueError:
        return None

    last_period_date: date | None = None
    for row in reversed(rows[1:]):
        if idx_is_period_day >= len(row):
            continue
        if _parse_boolish(row[idx_is_period_day]):
            if idx_entry_date < len(row):
                last_period_date = _parse_iso_date(row[idx_entry_date])
            break

    if last_period_date is None:
        return None

    return (entry_date - last_period_date).days + 1


def append_entry(*, entry_in: PeriodEntryIn, weather: dict[str, Any]) -> PeriodEntry:
    """Append one row to the local CSV file and return the fully built PeriodEntry."""
    weather_source = str(weather.get("weather_source", "auto_web"))
    weather_mapped = weather["weather"]

    entry = PeriodEntry(
        **entry_in.model_dump(),
        weather_source=weather_source,  # type: ignore[arg-type]
        weather=weather_mapped,  # type: ignore[arg-type]
    )

    path = _csv_path()
    entry.cycle_day = _compute_cycle_day_from_csv(path, entry.entry_date, entry.is_period_day)

    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(SHEET_COLUMNS)

    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(entry.to_sheet_row())

    return entry
