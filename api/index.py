import os
import sys

from flask_migrate import upgrade
from sqlalchemy import text

# Ensure root directory is in sys.path
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from app import create_app
from app.database import db

app = create_app()


def run_production_migrations():
    if os.getenv("VERCEL_ENV") != "production":
        return

    with app.app_context():
        engine = db.engine
        if engine.dialect.name != "postgresql":
            raise RuntimeError("Production migrations require PostgreSQL.")

        with engine.begin() as connection:
            connection.execute(
                text("SELECT pg_advisory_xact_lock(:lock_id)"),
                {"lock_id": 731202612},
            )
            app.logger.info("Applying database migrations before serving requests.")
            upgrade()


run_production_migrations()
