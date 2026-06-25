# ============================================================
# EcoBloom Guardian — Database Connection
# File: backend/database/connection.py
# ============================================================

import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# load_dotenv() reads your .env file and makes the values
# available via os.getenv(). Without this, DATABASE_URL would be None.
load_dotenv()

# Read the database URL from environment variables.
# Never hardcode passwords directly in code.
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env file")

# create_engine() sets up the connection to PostgreSQL.
# It doesn't connect immediately — it creates a "pool" of
# connections that get used when needed.
engine = create_engine(
    DATABASE_URL,
    echo=False        # set echo=True if you want to see SQL queries printed
)

# SessionLocal is a factory that creates database sessions.
# A session is one "conversation" with the database —
# you open it, do your queries, then close it.
SessionLocal = sessionmaker(
    autocommit=False,   # we manually commit changes
    autoflush=False,    # we control when data is written
    bind=engine         # connect to our PostgreSQL engine
)

# Base is the parent class all our table models will inherit from.
# SQLAlchemy uses it to track which classes represent database tables.
Base = declarative_base()


def get_db():
    """
    Dependency function used by FastAPI routes.
    Creates a database session, yields it to the route,
    then closes it automatically — even if an error occurs.

    Usage in a route:
        from backend.database.connection import get_db
        from sqlalchemy.orm import Session
        from fastapi import Depends

        @router.post("/something")
        def my_route(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db        # hand the session to the route function
    finally:
        db.close()      # always close, no matter what happens