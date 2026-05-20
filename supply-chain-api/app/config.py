"""
config.py — Application configuration
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Base configuration with sensible defaults for local development."""

    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-prod")
    DEBUG = os.environ.get("DEBUG", "true").lower() == "true"

    # SQLite database stored at project root
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", str(BASE_DIR / "supply_chain.db")
    )

    # CORS — allow all origins in dev; restrict in production
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
