# ============================================================
# EcoBloom Guardian — History Route
# File: backend/api/routes/history.py
# ============================================================

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from backend.database.connection import get_db
from backend.database.db_models import (
    HABPrediction,
    MicrobeRecommendation,
    AlertHistory,
    WaterMeasurement
)

router = APIRouter(prefix="/history", tags=["History"])


@router.get("/predictions")
def get_prediction_history(
    limit: int = Query(default=10, ge=1, le=100),
    risk_category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db)
):
    """
    Returns past HAB predictions, newest first.

    Query params:
        limit: how many records to return (default 10, max 100)
        risk_category: filter by "Low", "Medium", "High", "Critical"

    Example calls:
        GET /history/predictions
        GET /history/predictions?limit=5
        GET /history/predictions?risk_category=High
    """

    # Start building the database query
    query = db.query(HABPrediction)
    # db.query(HABPrediction) = SELECT * FROM hab_predictions

    # Apply optional filter if risk_category was provided
    if risk_category:
        query = query.filter(
            HABPrediction.risk_category == risk_category
        )
        # Adds: WHERE risk_category = 'High'

    # Order newest first, then limit results
    predictions = (
        query
        .order_by(HABPrediction.created_at.desc())
        .limit(limit)
        .all()
        # .all() executes the query and returns a list
    )

    # Format each row as a clean dict for the response
    return {
        "total_returned": len(predictions),
        "filter_applied": risk_category or "none",
        "predictions": [
            {
                "id": p.id,
                "measurement_id": p.measurement_id,
                "risk_score": p.risk_score,
                "risk_category": p.risk_category,
                "alert_message": p.alert_message,
                "model_version": p.model_version,
                "created_at": p.created_at,
            }
            for p in predictions
            # This is a list comprehension — it loops through predictions
            # and converts each SQLAlchemy object to a plain dict
        ]
    }


@router.get("/recommendations")
def get_recommendation_history(
    limit: int = Query(default=10, ge=1, le=100),
    plastic_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db)
):
    """
    Returns past microbe recommendations, newest first.

    Query params:
        limit: how many records to return
        plastic_type: filter by e.g. "PET", "PVC"
    """
    import json

    query = db.query(MicrobeRecommendation)

    if plastic_type:
        query = query.filter(
            MicrobeRecommendation.plastic_type == plastic_type.upper()
        )

    recommendations = (
        query
        .order_by(MicrobeRecommendation.created_at.desc())
        .limit(limit)
        .all()
    )

    return {
        "total_returned": len(recommendations),
        "filter_applied": plastic_type or "none",
        "recommendations": [
            {
                "id": r.id,
                "plastic_type": r.plastic_type,
                "location": r.location,
                "temperature": r.temperature,
                "ph": r.ph,
                # json.loads converts the stored string back to a list
                "recommended_microbes": json.loads(r.recommended_microbes),
                "confidence_score": r.confidence_score,
                "created_at": r.created_at,
            }
            for r in recommendations
        ]
    }


@router.get("/alerts")
def get_alert_history(
    limit: int = Query(default=10, ge=1, le=100),
    severity: Optional[str] = Query(default=None),
    db: Session = Depends(get_db)
):
    """
    Returns past alerts, newest first.
    Useful for the dashboard alert panel.
    """
    query = db.query(AlertHistory)

    if severity:
        query = query.filter(AlertHistory.severity == severity)

    alerts = (
        query
        .order_by(AlertHistory.created_at.desc())
        .limit(limit)
        .all()
    )

    return {
        "total_returned": len(alerts),
        "filter_applied": severity or "none",
        "alerts": [
            {
                "id": a.id,
                "alert_type": a.alert_type,
                "severity": a.severity,
                "message": a.message,
                "location": a.location,
                "is_resolved": a.is_resolved,
                "created_at": a.created_at,
            }
            for a in alerts
        ]
    }


@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    """
    Returns a single summary object for the dashboard home page.
    One call gives the frontend everything it needs to render
    the overview panel — total counts + latest readings.
    """
    total_predictions = db.query(HABPrediction).count()
    total_recommendations = db.query(MicrobeRecommendation).count()
    total_alerts = db.query(AlertHistory).count()
    total_measurements = db.query(WaterMeasurement).count()

    # Get counts by risk category
    from sqlalchemy import func
    category_counts = (
        db.query(
            HABPrediction.risk_category,
            func.count(HABPrediction.id).label("count")
        )
        .group_by(HABPrediction.risk_category)
        .all()
    )
    # func.count() = SQL COUNT() — counts rows per group

    # Get the latest prediction
    latest = (
        db.query(HABPrediction)
        .order_by(HABPrediction.created_at.desc())
        .first()
    )

    return {
        "summary": {
            "total_water_measurements": total_measurements,
            "total_hab_predictions": total_predictions,
            "total_microbe_recommendations": total_recommendations,
            "total_alerts": total_alerts,
        },
        "predictions_by_category": {
            row.risk_category: row.count
            for row in category_counts
        },
        "latest_prediction": {
            "risk_score": latest.risk_score,
            "risk_category": latest.risk_category,
            "created_at": latest.created_at,
        } if latest else None
    }