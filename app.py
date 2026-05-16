from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
import streamlit as st

load_dotenv(Path(__file__).resolve().parent / ".env")

from tracker.schema import (
    CycleDisrupter,
    MOOD_OPTIONS,
    PeriodEntryIn,
    PeriodFlow,
    SLEEP_QUALITY_OPTIONS,
    SYMPTOMS_OPTIONS,
)
from tracker.sheets import append_entry_to_google_sheets
from tracker.weather_14days import fetch_weather


st.set_page_config(page_title="Period Tracker", layout="centered")
st.title("Period Tracker")
st.caption("Submit a new entry to append it to your Google Sheet (or local CSV if backup mode is on).")


with st.form("period_entry_form"):
    col1, col2 = st.columns(2)

    with col1:
        entry_date = st.date_input("Entry date", help="Use the day you want this entry recorded.")

        mood_labels = [label for _, label in MOOD_OPTIONS]
        mood_selected = st.multiselect(
            "Mood (multi-select)",
            options=mood_labels,
            help="Select any moods that fit today.",
        )
        mood = [
            opt.value
            for opt, label in MOOD_OPTIONS
            if label in set(mood_selected)
        ]
        energy_level = st.slider(
            "Energy (exhausted → energized)",
            min_value=0,
            max_value=10,
            value=5,
            help="0 = exhausted, 10 = fully energized",
        )
        food_eaten = st.text_area(
            "Food eaten (optional)",
            help="Free text or a quick summary of what you ate.",
            height=80,
        )

        hours_of_sleep = st.slider(
            "Hours of sleep",
            min_value=0.0,
            max_value=14.0,
            value=8.0,
            step=0.5,
            help="How many hours you slept.",
        )
        sleep_quality_display_values = [label for _, label in SLEEP_QUALITY_OPTIONS]
        sleep_quality_values = st.multiselect(
            "Sleep quality (multi-select)",
            options=sleep_quality_display_values,
        )
        sleep_quality = [
            opt.value
            for opt, label in SLEEP_QUALITY_OPTIONS
            if label in set(sleep_quality_values)
        ]

        period_flow = st.selectbox(
            "Period flow",
            options=[p.value for p in PeriodFlow],
            format_func=lambda v: v.replace("_", " ").title(),
        )

    with col2:
        appetite = st.slider("Appetite (0-10)", min_value=0, max_value=10, value=5)
        movement = st.slider("Movement (0-10)", min_value=0, max_value=10, value=5)
        gut_health = st.slider("Gut health (0-10)", min_value=0, max_value=10, value=5)
        sex_drive = st.slider("Sex drive (0-10)", min_value=0, max_value=10, value=5)

        other_drugs = st.text_area(
            "Other drugs (optional)",
            help="Free text: alcohol, caffeine, weed, prescription meds, etc.",
            height=70,
        )

        cycle_disrupter_display = [d.value for d in CycleDisrupter]
        cycle_disrupters_display = st.multiselect(
            "Cycle disrupters (multi-select)",
            options=cycle_disrupter_display,
        )
        other_cycle_disrupters = st.text_input(
            "Other cycle disrupters (optional)",
            help="Free text if you need to add something not listed above.",
        )

        supplements = st.text_input("Supplements (optional)")

        symptoms_display = [label for _, label in SYMPTOMS_OPTIONS]
        symptoms_values = st.multiselect("Symptoms (multi-select)", options=symptoms_display)
        symptoms = [
            s.value
            for s, label in SYMPTOMS_OPTIONS
            if label in set(symptoms_values)
        ]

        dream_log = st.text_area("Dream log (optional)", height=90)

        notes = st.text_area("Notes (optional)", height=90)
        

    submitted = st.form_submit_button("Submit entry")


if submitted:
    try:
        entry_in = PeriodEntryIn(
            entry_date=entry_date,
            mood=mood,
            food_eaten=food_eaten.strip(),
            energy_level=energy_level,
            hours_of_sleep=hours_of_sleep,
            sleep_quality=sleep_quality,
            period_flow=period_flow,
            appetite=appetite,
            movement=movement,
            gut_health=gut_health,
            sex_drive=sex_drive,
            other_drugs=other_drugs.strip(),
            cycle_disrupters=cycle_disrupters_display,
            other_cycle_disrupters=other_cycle_disrupters.strip(),
            supplements=supplements.strip(),
            symptoms=symptoms,
            dream_log=dream_log.strip(),
            notes=notes.strip(),
        )

        st.info("Fetching weather from the web…")
        weather = fetch_weather(entry_date)

        saved = append_entry_to_google_sheets(entry_in=entry_in, weather=weather)
        st.success(f"Saved entry (entry_id={saved.entry_id}).")

        with st.expander("What was saved"):
            st.write(saved.model_dump())
    except Exception as e:  # pragma: no cover (UI only)
        st.error(f"Failed to submit entry: {e}")

