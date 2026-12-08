import os
import sys
from pathlib import Path

# Ensure backend/ is on Python path for `from app...` imports
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Vercel's filesystem is read-only except /tmp; use /tmp/marc8.db unless a remote DATABASE_URL is configured
if os.environ.get("VERCEL") and not os.environ.get("DATABASE_URL"):
    os.environ["DATABASE_URL"] = "sqlite:////tmp/marc8.db"

from app import main as app_main
from app.core.database import SessionLocal, engine
from app.main import app
from app.models.base import Base
from app.services.bootstrap import bootstrap_system

# Guarantee schema & bootstrap admin exist once per cold start (avoid double init in lifespan)
if not app_main._initialized:
    Base.metadata.create_all(bind=engine)
    _db = SessionLocal()
    try:
        bootstrap_system(_db)
    finally:
        _db.close()
    app_main._initialized = True
