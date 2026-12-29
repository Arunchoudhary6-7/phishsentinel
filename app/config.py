import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{PROJECT_ROOT / 'instance' / 'phishsentinel.db'}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    RATELIMIT_DEFAULT = "60 per minute"
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    REDIS_URL = os.getenv("REDIS_URL")
    REDIS_CACHE_PREFIX = os.getenv("REDIS_CACHE_PREFIX", "phishsentinel:scan-cache:")
    REDIS_SOCKET_TIMEOUT = float(os.getenv("REDIS_SOCKET_TIMEOUT", "0.2"))
    CACHE_TTL_SECONDS = 24 * 60 * 60
    L1_HIGH_CONFIDENCE = 0.95
    L1_LOW_CONFIDENCE = 0.05
    # Provisional fusion thresholds: Phase 7's Layer 1-only study does not
    # justify changing production fusion behavior. See benchmarks/results/phase7.
    SAFE_THRESHOLD = 30
    PHISHING_THRESHOLD = 70
    L1_MODEL_PATH = PROJECT_ROOT / "models" / "xgboost_calibrated.pkl"
    L2_REFERENCE_PATH = PROJECT_ROOT / "models" / "reference_embeddings.pkl"
    COMMUNITY_CONFIRMATION_REPORTS = 3
