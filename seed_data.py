"""Initialise the DB and load synthetic data:  python seed_data.py [--reset]"""
import sys
from app.database import init_db, SessionLocal, engine, Base
from app.services.seed import seed_database

if __name__ == "__main__":
    if "--reset" in sys.argv:
        from app import models  # noqa
        Base.metadata.drop_all(bind=engine)
    init_db()
    with SessionLocal() as db:
        print("Seeded." if seed_database(db) else "Database already has data (use --reset to rebuild).")
