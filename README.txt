# EcoBloom Guardian

AI-powered platform for:

- Harmful Algal Bloom prediction
- Microbial plastic remediation recommendation
- Alert generation
- Historical analytics dashboard

## Features

- FastAPI backend
- PostgreSQL database
- Swagger API documentation
- HAB prediction API
- Microbe recommendation engine
- Alert system
- Dashboard summary

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt

uvicorn backend.main:app --reload
```

## API Endpoints

GET /
GET /health

POST /predict

POST /recommend/microbe
GET /recommend/plastics

GET /history/predictions
GET /history/recommendations
GET /history/alerts
GET /history/summary