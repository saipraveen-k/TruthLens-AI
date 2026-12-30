"""Creates the tables and adds the rated sites, as the server does when it starts. On PostgreSQL it also runs init.sql.

Run it from backend/, so it finds your .env:  python ../database/init_db.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "backend"))

from app.models import article_model, cache_model, source_model, user_model  # noqa: E402, F401
from app.models.database import Base, SessionLocal, engine  # noqa: E402
from app.services.known_sources import add_known_sources  # noqa: E402

Base.metadata.create_all(engine)
with SessionLocal() as db:
    add_known_sources(db)
if engine.dialect.name == "postgresql":
    with engine.begin() as connection:
        connection.exec_driver_sql((HERE / "init.sql").read_text(encoding="utf-8"))
print("The database is ready.")
