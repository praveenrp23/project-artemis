"""Centralized configuration loader for Project Artemis."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Directories
DATABASE_DIR = BASE_DIR / "database"
MISSING_PERSONS_DIR = DATABASE_DIR / "missing_persons"
WANTED_CRIMINALS_DIR = DATABASE_DIR / "wanted_criminals"
CAPTURES_DIR = BASE_DIR / "captures"
LOGS_DIR = BASE_DIR / "logs"
LOCAL_LOG_CSV = LOGS_DIR / "sightings.csv"

# Ensure runtime directories exist
for _dir in (MISSING_PERSONS_DIR, WANTED_CRIMINALS_DIR, CAPTURES_DIR, LOGS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)


def parse_camera_source(raw_value: str):
    """Return int index for local webcams (e.g. '0') or string URL for RTSP/IP streams."""
    raw_value = raw_value.strip()
    if raw_value.isdigit():
        return int(raw_value)
    return raw_value


# Camera Settings
CAMERA_SOURCE = parse_camera_source(os.getenv("CAMERA_SOURCE", "0"))
CAMERA_ID = os.getenv("CAMERA_ID", "CAM_01_MAIN_GATE")
CAMERA_LOCATION = os.getenv("CAMERA_LOCATION", "Local Edge Node")

# AI Engine Settings
FRAME_SCALE = float(os.getenv("FRAME_SCALE", "0.25"))
MATCH_TOLERANCE = float(os.getenv("MATCH_TOLERANCE", "0.50"))
ALERT_COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "60"))

# Firebase Realtime Database
FIREBASE_CREDENTIALS_PATH = os.getenv("FIREBASE_CREDENTIALS_PATH", "").strip()
FIREBASE_DB_URL = os.getenv("FIREBASE_DB_URL", "").strip()

# Twilio SMS (Hermes Protocol)
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "").strip()
POLICE_DISPATCH_NUMBER = os.getenv("POLICE_DISPATCH_NUMBER", "").strip()
