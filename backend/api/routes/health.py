# ============================================================
# EcoBloom Guardian — Health Check Route
# File: backend/api/routes/health.py
# ============================================================

from fastapi import APIRouter
from datetime import datetime

# APIRouter groups related endpoints together.
# prefix="/health" means all routes here start with /health
# tags=["health"] groups them in the /docs page
router = APIRouter(prefix="/health", tags=["health"])

@router.get("/")
def health_check():
    """
    Returns server status and current timestamp.
    Render and Railway ping this to confirm your app is alive.
    """
    return {
        "status": "healthy",
        "project": "EcoBloom Guardian",
        "timestamp": datetime.utcnow().isoformat(),
        "modules": {
            "hab_predictor": "pending model handoff",
            "microbe_recommender": "ready",
            "database": "connecting"
        }
    }