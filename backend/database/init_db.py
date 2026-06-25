# ============================================================
# EcoBloom Guardian — Database Initialiser
# File: backend/database/init_db.py
# Run this ONCE to create all tables in PostgreSQL
# ============================================================

from backend.database.connection import engine, Base
from backend.database import db_models  # noqa — imports trigger table registration

def init_database():
    print("Creating database tables...")
    # create_all() looks at all classes that inherit from Base
    # and creates their corresponding tables in PostgreSQL.
    # If a table already exists, it skips it — safe to run multiple times.
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully:")
    print("  ✓ water_measurements")
    print("  ✓ hab_predictions")
    print("  ✓ microbe_recommendations")
    print("  ✓ alert_history")

if __name__ == "__main__":
    init_database()