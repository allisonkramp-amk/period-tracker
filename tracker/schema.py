from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import Literal
from uuid import uuid4

from pyarrow import DictionaryArray
from pydantic import BaseModel, Field

DELIM = "|"


class Mood(str, Enum):
    anxious = "anxious"
    avoidant = "avoidant"
    happy = "happy"
    sad = "sad"
    depressed = "depressed"
    angry = "angry"
    stressed = "stressed"
    dull = "dull"
    irritable = "irritable"
    cuddly = "cuddly"
    excited = "excited"
    social = "social"
    confident = "confident"
    inspired = "inspired"


class SleepQuality(str, Enum):
    night_sweats = "night_sweats"
    woke_up_from_nightmares_scared = "woke_up_from_nightmares_scared"
    woke_up_from_nightmares_fine = "woke_up_from_nightmares_fine"
    nightmares_but_slept_through_night = "nightmares_but_slept_through_night"
    no_nightmares = "no_nightmares"
    woke_up_multiple_times = "woke_up_multiple_times"
    woke_up_once = "woke_up_once"
    the_cat = "the_cat"


class PeriodFlow(str, Enum):
    none = "none"
    spotting = "spotting"
    light = "light"
    medium = "medium"
    heavy = "heavy"
    very_heavy = "very_heavy"


class CycleDisrupter(str, Enum):
    travel = "travel"
    sickness = "sickness"
    stress = "stress"
    trauma = "trauma"
    injury = "injury"


class Symptom(str, Enum):
    headache = "headache"
    cramps = "cramps"
    acne = "acne"
    migraine = "migraine"
    extreme_fatigue = "extreme_fatigue"
    ovulation_pain = "ovulation_pain"
    nausea = "nausea"
    back_pain = "back_pain"
    insomnia = "insomnia"
    joint_pain = "joint_pain"
    night_sweats = "night_sweats"
    hot_flashes = "hot_flashes"
    hives = "hives"
    feeling_hot = "feeling_hot"
    feeling_cold = "feeling_cold"


MOOD_OPTIONS: list[tuple[Mood, str]] = [
    (Mood.anxious, "Anxious"),
    (Mood.avoidant, "Avoidant"),
    (Mood.happy, "Happy"),
    (Mood.sad, "Sad"),
    (Mood.depressed, "Depressed"),
    (Mood.angry, "Angry"),
    (Mood.stressed, "Stressed"),
    (Mood.dull, "Dull"),
    (Mood.irritable, "Irritable"),
    (Mood.cuddly, "Cuddly"),
    (Mood.excited, "Excited"),
    (Mood.social, "Social"),
    (Mood.confident, "Confident"),
    (Mood.inspired, "Inspired"),
]

SLEEP_QUALITY_OPTIONS: list[tuple[SleepQuality, str]] = [
    (SleepQuality.night_sweats, "Night sweats"),
    (SleepQuality.woke_up_from_nightmares_scared, "Woke up from nightmares scared"),
    (SleepQuality.woke_up_from_nightmares_fine, "Woke up from nightmares fine"),
    (SleepQuality.nightmares_but_slept_through_night, "Nightmares but slept through night"),
    (SleepQuality.no_nightmares, "No nightmares"),
    (SleepQuality.woke_up_multiple_times, "Woke up multiple times"),
    (SleepQuality.woke_up_once, "Woke up once"),
    (SleepQuality.the_cat, "The cat"),
]

SYMPTOMS_OPTIONS: list[tuple[Symptom, str]] = [
    (Symptom.headache, "Headache"),
    (Symptom.cramps, "Cramps"),
    (Symptom.acne, "Acne"),
    (Symptom.migraine, "Migraine"),
    (Symptom.extreme_fatigue, "Extreme fatigue"),
    (Symptom.ovulation_pain, "Ovulation pain"),
    (Symptom.nausea, "Nausea"),
    (Symptom.back_pain, "Back pain"),
    (Symptom.insomnia, "Insomnia"),
    (Symptom.joint_pain, "Joint pain"),
    (Symptom.night_sweats, "Night sweats"),
    (Symptom.hot_flashes, "Hot flashes"),
    (Symptom.hives, "Hives"),
    (Symptom.feeling_hot, "Feeling hot"),
    (Symptom.feeling_cold, "Feeling cold"),
]

SHEET_COLUMNS: list[str] = [
    "entry_id",
    "entry_timestamp",
    "entry_date",
    "cycle_day",
    "is_period_day",
    "dream_log",
    "notes",
    "mood",
    "food_eaten",
    "energy_level",
    "hours_of_sleep",
    "sleep_quality",
    "weather_source",
    "weather",
    "period_flow",
    "appetite",
    "movement",
    "gut_health",
    "sex_drive",
    "other_drugs",
    "cycle_disrupters",
    "supplements",
    "symptoms",
]


def _join(values: list[str]) -> str:
    # Avoid corrupting the delimiter if someone types it in free text.
    safe = [v.replace(DELIM, "/") for v in values if v is not None and str(v).strip() != ""]
    return DELIM.join(safe)


class PeriodEntryIn(BaseModel):
    entry_date: date

    mood: list[Mood] = Field(default_factory=list)
    food_eaten: str = ""
    energy_level: int = Field(ge=0, le=10, description="0=exhausted, 10=fully energized")

    hours_of_sleep: float = Field(ge=0, le=24, description="Hours slept")
    sleep_quality: list[SleepQuality] = Field(default_factory=list)

    period_flow: PeriodFlow

    appetite: int = Field(ge=0, le=10, description="0=low appetite, 10=high appetite")
    movement: int = Field(ge=0, le=10, description="0=sedentary, 10=very active")
    gut_health: int = Field(ge=0, le=10, description="0=poor gut, 10=great gut")
    sex_drive: int = Field(ge=0, le=10, description="0=none, 10=high")

    other_drugs: str = ""

    cycle_disrupters: list[CycleDisrupter] = Field(default_factory=list)
    other_cycle_disrupters: str = ""

    supplements: str = ""
    symptoms: list[Symptom] = Field(default_factory=list)

    dream_log: str = ""

    notes: str = ""

    @property
    def is_period_day(self) -> bool:
        return self.period_flow != PeriodFlow.none


class PeriodEntry(PeriodEntryIn):
    entry_id: str = Field(default_factory=lambda: str(uuid4()))
    entry_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc).replace(microsecond=0)
    )

    cycle_day: int | None = None

    weather_source: Literal["auto_web"] = "auto_web"
    weather: dict = {}

    def to_sheet_row(self) -> list[str]:
        sleep_quality_cell = _join([q.value for q in self.sleep_quality])
        symptoms_cell = _join([s.value for s in self.symptoms])

        disrupter_values = [d.value for d in self.cycle_disrupters]
        other = self.other_cycle_disrupters.strip()
        if other:
            # Keep it in the same column as requested (“plus free text”).
            disrupter_values.append(f"other:{other}")
        disrupters_cell = _join(disrupter_values)
        mood_cell = _join([m.value for m in self.mood])

        return [
            self.entry_id,
            self.entry_timestamp.isoformat(),
            self.entry_date.isoformat(),
            "" if self.cycle_day is None else str(self.cycle_day),
            str(self.is_period_day),
            self.notes,
            mood_cell,
            self.food_eaten,
            str(self.energy_level),
            str(self.hours_of_sleep),
            sleep_quality_cell,
            self.weather_source,
            self.weather,
            self.period_flow.value,
            str(self.appetite),
            str(self.movement),
            str(self.gut_health),
            str(self.sex_drive),
            self.other_drugs,
            disrupters_cell,
            self.supplements,
            symptoms_cell,
        ]

