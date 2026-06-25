# ============================================================
# EcoBloom Guardian — Microbe Recommendation Route
# File: backend/api/routes/recommend.py
# ============================================================

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
import json

from backend.database.connection import get_db
from backend.database.db_models import MicrobeRecommendation, AlertHistory
from backend.models.schemas import (
    MicrobeRecommendationInput,
    MicrobeRecommendationResponse
)
from backend.services.microbe_recommender import get_recommendations

router = APIRouter(prefix="/recommend", tags=["Microbe Recommendation"])


@router.post("/microbe", response_model=MicrobeRecommendationResponse)
def recommend_microbe(
    data: MicrobeRecommendationInput,
    db: Session = Depends(get_db)
):
    """
    Accepts plastic type + environmental conditions.
    Returns top 3 plastic-degrading microorganism recommendations.
    Saves result to database.
    """

    # ── 1. Run recommendation engine ─────────────────────────
    result = get_recommendations(
        plastic_type=data.plastic_type,
        temperature=data.temperature,
        ph=data.ph,
        top_n=3
    )

    # ── 2. Handle no results ──────────────────────────────────
    if not result["recommendations"]:
        raise HTTPException(
            status_code=404,
            detail=f"No compatible microorganisms found for plastic type "
                   f"'{data.plastic_type}'. Supported types: "
                   f"PET, PE, PP, PS, PU, PVC, HDPE, LDPE"
        )
        # HTTPException sends a proper error response to the frontend
        # with a clear message instead of crashing

    # ── 3. Extract microbe names as a simple list ─────────────
    microbe_names = [r["name"] for r in result["recommendations"]]
    # e.g. ["Ideonella sakaiensis", "Bacillus subtilis", "Pseudomonas putida"]

    # ── 4. Save to database ───────────────────────────────────
    recommendation = MicrobeRecommendation(
        plastic_type=data.plastic_type,
        location=data.location,
        temperature=data.temperature,
        ph=data.ph,
        recommended_microbes=json.dumps(microbe_names),
        # json.dumps converts the list to a string for storage
        # e.g. '["Ideonella sakaiensis", "Bacillus subtilis"]'
        confidence_score=result["confidence_score"]
    )
    db.add(recommendation)
    db.commit()
    db.refresh(recommendation)

    # ── 5. Log to alert history if confidence is low ──────────
    if result["confidence_score"] < 0.5:
        alert_log = AlertHistory(
            alert_type="PLASTIC_DETECTED",
            severity="Medium",
            message=(
                f"Low confidence recommendation for {data.plastic_type}. "
                f"Environmental conditions may limit microbial activity."
            ),
            location=data.location
        )
        db.add(alert_log)
        db.commit()

    # ── 6. Return response ────────────────────────────────────
    return MicrobeRecommendationResponse(
        recommendation_id=recommendation.id,
        plastic_type=data.plastic_type,
        recommended_microbes=microbe_names,
        confidence_score=result["confidence_score"],
        conditions_matched=result["conditions"],
        timestamp=datetime.utcnow()
    )


@router.get("/plastics")
def list_supported_plastics():
    """
    Returns a list of all supported plastic types.
    Frontend can use this to populate a dropdown menu.
    No database needed — this is static data.
    """
    return {
        "supported_plastics": [
            {"code": "PET",  "name": "Polyethylene Terephthalate", "example": "Bottles, food containers"},
            {"code": "PE",   "name": "Polyethylene",               "example": "Bags, films"},
            {"code": "HDPE", "name": "High-Density Polyethylene",  "example": "Pipes, containers"},
            {"code": "LDPE", "name": "Low-Density Polyethylene",   "example": "Squeeze bottles"},
            {"code": "PP",   "name": "Polypropylene",              "example": "Packaging, car parts"},
            {"code": "PS",   "name": "Polystyrene",                "example": "Foam cups, packaging"},
            {"code": "PVC",  "name": "Polyvinyl Chloride",         "example": "Pipes, cables"},
            {"code": "PU",   "name": "Polyurethane",               "example": "Foam, insulation"},
        ]
    }