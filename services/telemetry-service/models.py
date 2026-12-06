"""Request and response models for the telemetry service."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DailyReading(BaseModel):
    """One day of wearable metrics plus the patient's pain score."""

    patient_id: int
    day: int = Field(ge=1, description="Days since surgery, starting at 1")
    steps: int = Field(ge=0)
    resting_hr: int = Field(ge=30, le=200)
    sleep_hours: float = Field(ge=0, le=24)
    pain: int = Field(ge=0, le=10)
    recorded_at: datetime = Field(default_factory=_utc_now)

    @field_validator("recorded_at")
    @classmethod
    def _in_utc(cls, value: datetime) -> datetime:
        """Keep every time in UTC, whichever store it comes from.

        A time sent without a zone is taken to be UTC already.
        """
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class SimulationConfig(BaseModel):
    seconds_per_day: float = Field(gt=0)
    total_days: int = Field(gt=0)
