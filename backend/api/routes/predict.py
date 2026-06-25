# ============================================================
# EcoBloom Guardian — HAB Prediction Route
# File: backend/api/routes/predict.py
# ============================================================

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from backend.database.connection import get_db
from backend.database.db_models import WaterMeasurement, HABPrediction, AlertHistory
from backend.models.schemas import WaterMeasurementInput, HABPredictionResponse
from backend.utils.alert_engine import generate_alert, get_mock_prediction

router = APIRouter(prefix="/predict", tags=["HAB Prediction"])


@router.post("/", response_model=HABPredictionResponse)
def predict_hab_risk(
    data: WaterMeasurementInput,
    db: Session = Depends(get_db)
):
    """
    Receives water quality measurements, saves them,
    runs prediction, saves result, returns risk assessment.

    Args:
        data: validated WaterMeasurementInput (Pydantic handles validation)
        db: database session (FastAPI injects this via Depends)
    """

    # ── 1. Save raw measurement to database ──────────────────
    # We save BEFORE predicting so even if prediction fails,
    # we have a record of the submitted data.
    measurement = WaterMeasurement(
        ph=data.ph,
        hardness=data.hardness,
        solids=data.solids,
        conductivity=data.conductivity,
        organic_carbon=data.organic_carbon,
        turbidity=data.turbidity,
        dissolved_oxygen=data.dissolved_oxygen,
        nitrate=data.nitrate,
        phosphate=data.phosphate,
        temperature=data.temperature,
        rainfall=data.rainfall,
        location=data.location,
        submitted_by=data.submitted_by
    )
    db.add(measurement)       # stage the row for insertion
    db.commit()               # write it to PostgreSQL
    db.refresh(measurement)   # load the auto-generated id back

    # ── 2. Get risk score ─────────────────────────────────────
    # Right now this calls our mock function.
    # When ML teammate delivers model, replace these 3 lines:
    #
    #   from backend.services.hab_predictor import predict
    #   risk_score = predict(data.dict())
    #
    # Everything else in this route stays identical.

    input_dict = data.dict()
    risk_score = get_mock_prediction(input_dict)

    # ── 3. Generate alert from score ─────────────────────────
    alert_info = generate_alert(risk_score)
    # alert_info = {"risk_category": "High", "alert_message": "...", "color_code": "..."}

    # ── 4. Save prediction result to database ─────────────────
    prediction = HABPrediction(
        measurement_id=measurement.id,
        risk_score=risk_score,
        risk_category=alert_info["risk_category"],
        alert_message=alert_info["alert_message"],
        model_version="v1.0-mock"   # change to "v1.0" when real model arrives
    )
    db.add(prediction)
    db.commit()
    db.refresh(prediction)

    # ── 5. Log to alert history if Medium or above ────────────
    if alert_info["risk_category"] != "Low":
        alert_log = AlertHistory(
            alert_type="HAB_RISK",
            severity=alert_info["risk_category"],
            message=alert_info["alert_message"],
            location=data.location
        )
        db.add(alert_log)
        db.commit()

    # ── 6. Return response ────────────────────────────────────
    return HABPredictionResponse(
        measurement_id=measurement.id,
        risk_score=risk_score,
        risk_category=alert_info["risk_category"],
        alert_message=alert_info["alert_message"],
        model_version="v1.0-mock",
        timestamp=datetime.utcnow()
    )