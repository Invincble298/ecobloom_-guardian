# ============================================================
# EcoBloom Guardian — FastAPI Application Entry Point
# File: backend/main.py
# ============================================================

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database.connection import engine, Base
from backend.database import db_models
from backend.api.routes import health, predict, recommend,history

# Creates tables automatically when server starts
Base.metadata.create_all(bind=engine)

# Create FastAPI app
app = FastAPI(
    title="EcoBloom Guardian API",
    description="HAB Prediction + Microbial Plastic Remediation Backend",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(health.router)
app.include_router(predict.router)
app.include_router(recommend.router)
app.include_router(history.router)

# Root endpoint
@app.get("/")
def root():
    return {
        "project": "EcoBloom Guardian",
        "status": "running",
        "docs": "/docs"
    }