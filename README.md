# Period Tracker (Streamlit)

This project provides a Streamlit UI for submitting period/cycle + wellness entries. **By default we recommend saving to a local CSV file** on your machine (spreadsheet-friendly: open in Excel, Numbers, etc.). **Google Sheets is optional** if you want cloud sync instead.

Weather is fetched from the web (open-meteo) on each submit using your fixed home location (`HOME_LAT`, `HOME_LON`).

## Quick start (local storage — recommended)

1. Install dependencies:

```powershell
pip install -r requirements.txt
```

2. Turn on **local storage (backup) mode** via `.env`:

- Copy **`.env.example`** to **`.env`** in the project root (if you don’t already have one). **`PERIOD_TRACKER_LOCAL_BACKUP=1`** turns on CSV backup when Google Sheets isn’t configured.
- The app loads **`.env`** on startup with **`python-dotenv`** (see the top of `app.py`). Use `0` or remove the line when using Sheets with full `GSPREAD_*` configuration.
- Optional in **`.env`**: `PERIOD_TRACKER_CSV_PATH` to change where the CSV is written (default: `period_entries.csv` next to `app.py`).
- Shell environment variables still take precedence over `.env` if both are set (e.g. `$env:PERIOD_TRACKER_LOCAL_BACKUP = "0"` in PowerShell overrides the file).

3. Configure Streamlit secrets for **weather only**:

- Copy `./.streamlit/secrets.toml.example` to `./.streamlit/secrets.toml`
- Set `HOME_LAT` and `HOME_LON` (you can remove or ignore any `GSPREAD_*` keys if you are not using Google Sheets)

4. Run the app:

```powershell
streamlit run app.py
```

Submissions append to **`period_entries.csv`** in the project folder (same column layout as a sheet), unless you set **`PERIOD_TRACKER_CSV_PATH`** in `.env` or in the environment.

You do **not** need Google Cloud, a service account, or the Sheets API for this path.

## Optional: Google Sheets instead of CSV

If you want each row written to a Google Sheet:

1. Add the `GSPREAD_*` values to `./.streamlit/secrets.toml` (see the example file).
2. In **`.env`**, set `PERIOD_TRACKER_LOCAL_BACKUP=0` or delete that line, so the app uses Sheets instead of falling back to CSV when credentials are present.
3. Create a spreadsheet, enable **Google Sheets API** for a service account, and **share** the doc with `GSPREAD_CLIENT_EMAIL` as **Editor**.
4. The app can create the worksheet named in `GSPREAD_WORKSHEET_NAME` if it is missing and will align the header row to the schema.

If Sheets is misconfigured, you can still fall back to CSV by setting **`PERIOD_TRACKER_LOCAL_BACKUP=1`**.

## Spreadsheet-style columns

Multi-select fields are stored in single cells using `|` as a delimiter (e.g. `happy|anxious` for mood, `headache|cramps` for symptoms, and `sleep_quality` options).
`hours_of_sleep` is stored as a numeric value.

## Weather mapping

- `sunny` when cloud cover is <= 20%
- `overcast` when cloud cover is >= 60%
- `other` otherwise

If cloud cover is unavailable, the app falls back to open-meteo weather codes.
