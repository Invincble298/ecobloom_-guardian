# ============================================================
# EcoBloom Guardian — Database Table Definitions
# File: backend/database/db_models.py
# ============================================================

from sqlalchemy import Column, Integer, Float, String, DateTime, Text
from sqlalchemy.sql import func
from backend.database.connection import Base

# Each class below = one table in PostgreSQL.
# Each class attribute with Column() = one column in that table.


# ── Table 1: water_measurements ──────────────────────────────
# Stores every set of water quality readings submitted to the API.
# These are the raw inputs before prediction.

class WaterMeasurement(Base):

    __tablename__ = "water_measurements"
    # __tablename__ tells SQLAlchemy what to call this table in PostgreSQL

    id = Column(Integer, primary_key=True, index=True)
    # primary_key=True → unique ID for every row, auto-increments
    # index=True → creates a database index, makes lookups by ID faster

    ph = Column(Float, nullable=False)
    # Float stores decimal numbers like 7.4
    # nullable=False means this field is REQUIRED — API will reject without it

    hardness = Column(Float, nullable=True)
    solids = Column(Float, nullable=True)
    conductivity = Column(Float, nullable=True)
    organic_carbon = Column(Float, nullable=True)
    turbidity = Column(Float, nullable=True)
    dissolved_oxygen = Column(Float, nullable=True)
    nitrate = Column(Float, nullable=True)
    phosphate = Column(Float, nullable=True)
    temperature = Column(Float, nullable=True)
    rainfall = Column(Float, nullable=True)

    location = Column(String(255), nullable=True)
    # String(255) = text up to 255 characters
    # nullable=True = optional field

    submitted_by = Column(String(255), nullable=True)
    # who submitted this reading (username or device ID)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # server_default=func.now() → PostgreSQL fills this automatically
    # with the current timestamp when a row is inserted


# ── Table 2: hab_predictions ─────────────────────────────────
# Stores every HAB prediction result.
# Linked to water_measurements so we know which reading caused which prediction.

class HABPrediction(Base):

    __tablename__ = "hab_predictions"

    id = Column(Integer, primary_key=True, index=True)

    measurement_id = Column(Integer, nullable=True)
    # Links back to water_measurements.id
    # We keep it simple (no foreign key constraint) for hackathon speed

    risk_score = Column(Float, nullable=False)
    # The probability output from the ML model (0.0 to 1.0)

    risk_category = Column(String(50), nullable=False)
    # "Low", "Medium", "High", "Critical"

    alert_message = Column(Text, nullable=False)
    # The human-readable alert text sent to dashboard/SMS

    model_version = Column(String(50), default="v1.0")
    # Tracks which version of the ML model made this prediction
    # Useful when your ML teammate updates the model

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ── Table 3: microbe_recommendations ─────────────────────────
# Stores every recommendation made by the plastic remediation module.

class MicrobeRecommendation(Base):

    __tablename__ = "microbe_recommendations"

    id = Column(Integer, primary_key=True, index=True)

    plastic_type = Column(String(100), nullable=False)
    # e.g. "PET", "HDPE", "PVC"

    location = Column(String(255), nullable=True)

    temperature = Column(Float, nullable=True)
    ph = Column(Float, nullable=True)

    recommended_microbes = Column(Text, nullable=False)
    # We store this as a JSON string for simplicity
    # e.g. '["Ideonella sakaiensis", "Pseudomonas putida"]'

    confidence_score = Column(Float, nullable=True)
    # How well the conditions matched the microbe's requirements (0–1)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ── Table 4: alert_history ───────────────────────────────────
# Keeps a log of every alert that was triggered.
# Useful for dashboard history view and audit trail.

class AlertHistory(Base):

    __tablename__ = "alert_history"

    id = Column(Integer, primary_key=True, index=True)

    alert_type = Column(String(50), nullable=False)
    # "HAB_RISK" or "PLASTIC_DETECTED"

    severity = Column(String(50), nullable=False)
    # "Low", "Medium", "High", "Critical"

    message = Column(Text, nullable=False)

    location = Column(String(255), nullable=True)

    is_resolved = Column(String(10), default="false")
    # Whether someone has acknowledged this alert

    created_at = Column(DateTime(timezone=True), server_default=func.now())