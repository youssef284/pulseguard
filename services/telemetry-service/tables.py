"""Database tables owned by the telemetry service.

The checks repeat the limits in models.DailyReading, so the database
rejects bad rows even if they arrive some other way than the API.
"""

from sqlalchemy import (CheckConstraint, Column, DateTime, Float, Integer, MetaData,
                        SmallInteger, Table, func)

metadata = MetaData()

daily_readings = Table(
    "daily_readings",
    metadata,
    # One row per patient per day; posting the same day again replaces it.
    Column("patient_id", Integer, primary_key=True),
    Column("day", Integer, primary_key=True),
    Column("steps", Integer, nullable=False),
    Column("resting_hr", SmallInteger, nullable=False),
    Column("sleep_hours", Float, nullable=False),
    Column("pain", SmallInteger, nullable=False),
    Column("recorded_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("day >= 1", name="ck_daily_readings_day"),
    CheckConstraint("steps >= 0", name="ck_daily_readings_steps"),
    CheckConstraint("resting_hr BETWEEN 30 AND 200", name="ck_daily_readings_resting_hr"),
    CheckConstraint("sleep_hours BETWEEN 0 AND 24", name="ck_daily_readings_sleep_hours"),
    CheckConstraint("pain BETWEEN 0 AND 10", name="ck_daily_readings_pain"),
)
