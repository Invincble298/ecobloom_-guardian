# ============================================================
# EcoBloom Guardian — Pydantic Schemas
# File: backend/models/schemas.py
# ============================================================

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime


# ── Input schema: what the frontend sends to POST /predict ───
class WaterMeasurementInput(BaseModel):
    """
    Defines every field the frontend must send for a HAB prediction.
    Pydantic automatically validates types and ranges.
    If any field fails validation, FastAPI returns a 422 error
    with a clear message — you write zero validation code yourself.
    """

    ph: float = Field(..., ge=0.0, le=14.0,
                      description="pH of water (0–14)")
    # Field(...) means this field is REQUIRED — no default value
    # ge=0.0 means "greater than or equal to 0"
    # le=14.0 means "less than or equal to 14"
    # If someone sends ph=99, Pydantic rejects it automatically

    hardness: Optional[float] = Field(None, ge=0,
                                      description="Water hardness mg/L")
    # Optional[float] means this field can be missing or null
    # None is the default if not provided

    solids: Optional[float] = Field(None, ge=0,
                                    description="Total dissolved solids mg/L")

    conductivity: Optional[float] = Field(None, ge=0,
                                          description="Electrical conductivity μS/cm")

    organic_carbon: Optional[float] = Field(None, ge=0,
                                            description="Total organic carbon mg/L")

    turbidity: Optional[float] = Field(None, ge=0,
                                       description="Turbidity NTU")

    dissolved_oxygen: Optional[float] = Field(None, ge=0,
                                              description="Dissolved oxygen mg/L")

    nitrate: Optional[float] = Field(None, ge=0,
                                     description="Nitrate concentration mg/L")

    phosphate: Optional[float] = Field(None, ge=0,
                                       description="Phosphate concentration mg/L")

    temperature: Optional[float] = Field(None, ge=-10, le=50,
                                         description="Water temperature °C")

    rainfall: Optional[float] = Field(None, ge=0,
                                      description="Rainfall mm over past 7 days")

    location: Optional[str] = Field(None, max_length=255,
                                    description="Location name or coordinates")

    submitted_by: Optional[str] = Field(None, max_length=255,
                                        description="Username or device ID")

    @validator('ph')
    def ph_must_be_realistic(cls, v):
        """
        Custom validator — runs after type check.
        pH of exactly 0 or exactly 14 is extremely rare in nature.
        We warn but still accept it.
        """
        if v == 0.0:
            raise ValueError("pH of 0 is not realistic for water samples")
        return v

    class Config:
        # Allows FastAPI to show example values in /docs
        json_schema_extra = {
            "example": {
                "ph": 7.4,
                "hardness": 196.0,
                "solids": 20000.0,
                "conductivity": 400.0,
                "organic_carbon": 15.0,
                "turbidity": 4.0,
                "dissolved_oxygen": 5.5,
                "nitrate": 8.0,
                "phosphate": 1.2,
                "temperature": 28.0,
                "rainfall": 45.0,
                "location": "Hussain Sagar Lake, Hyderabad",
                "submitted_by": "field_sensor_01"
            }
        }


# ── Output schema: what POST /predict sends back ─────────────
class HABPredictionResponse(BaseModel):
    """
    Defines what the API returns after a prediction.
    Frontend reads exactly these fields.
    """
    measurement_id: int
    risk_score: float          # 0.0 to 1.0 — model confidence
    risk_category: str         # "Low" / "Medium" / "High" / "Critical"
    alert_message: str         # human-readable alert
    model_version: str
    timestamp: datetime


# ── Input schema: POST /recommend_microbe ────────────────────
class MicrobeRecommendationInput(BaseModel):
    """
    Input for the plastic remediation recommendation engine.
    """
    plastic_type: str = Field(..., description="Type of plastic e.g. PET, HDPE, PVC")
    location: Optional[str] = Field(None, description="Location name")
    temperature: Optional[float] = Field(None, ge=-10, le=60,
                                         description="Ambient temperature °C")
    ph: Optional[float] = Field(None, ge=0, le=14,
                                description="pH of environment")

    class Config:
        json_schema_extra = {
            "example": {
                "plastic_type": "PET",
                "location": "Hussain Sagar Lake, Hyderabad",
                "temperature": 30.0,
                "ph": 7.2
            }
        }


# ── Output schema: POST /recommend_microbe ───────────────────
class MicrobeRecommendationResponse(BaseModel):
    recommendation_id: int
    plastic_type: str
    recommended_microbes: List[str]   # list of organism names
    confidence_score: float
    conditions_matched: dict          # which conditions matched
    timestamp: datetime