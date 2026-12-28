"""Hermes Protocol & Bandwidth-Bypass Alerting Module.

Handles:
1. Cropping and Base64-compressing only matched evidence frames (~50 KB).
2. Pushing structured sightings to Firebase Realtime Database (when configured).
3. Automatic local CSV + snapshot fallback for Dead-Zone Resilience.
4. Dispatching Twilio SMS alerts to beat officers with cooldown throttling.
"""

import base64
import csv
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

import cv2
import numpy as np

from src.config import (
    ALERT_COOLDOWN_SECONDS,
    CAMERA_ID,
    CAMERA_LOCATION,
    CAPTURES_DIR,
    FIREBASE_CREDENTIALS_PATH,
    FIREBASE_DB_URL,
    LOCAL_LOG_CSV,
    POLICE_DISPATCH_NUMBER,
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_PHONE_NUMBER,
)


class HermesNotifier:
    """Manages evidence compression, cloud sync, offline caching, and SMS dispatch."""

    def __init__(self, cooldown_seconds: int = ALERT_COOLDOWN_SECONDS) -> None:
        self.cooldown_seconds = cooldown_seconds
        self._last_alert_ts: Dict[str, float] = {}
        self._firebase_ref = None
        self._twilio_client = None

        self._init_firebase()
        self._init_twilio()

    def _init_firebase(self) -> None:
        if not (FIREBASE_CREDENTIALS_PATH and FIREBASE_DB_URL):
            print("[INFO] Firebase not configured -> Running in Offline/Local Logging Mode.")
            return

        cred_path = Path(FIREBASE_CREDENTIALS_PATH)
        if not cred_path.exists():
            print(f"[WARN] Firebase credentials file not found at {cred_path}. Using local fallback.")
            return

        try:
            import firebase_admin
            from firebase_admin import credentials, db

            if not firebase_admin._apps:
                cred = credentials.Certificate(str(cred_path))
                firebase_admin.initialize_app(cred, {"databaseURL": FIREBASE_DB_URL})
            self._firebase_ref = db.reference("artemis_sightings")
            print("[INFO] Connected to Firebase Realtime Database.")
        except Exception as exc:
            print(f"[WARN] Firebase initialization failed ({exc}). Falling back to local logs.")

    def _init_twilio(self) -> None:
        if not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER, POLICE_DISPATCH_NUMBER]):
            print("[INFO] Twilio not configured -> SMS dispatch disabled.")
            return

        try:
            from twilio.rest import Client

            self._twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
            print("[INFO] Hermes Protocol (Twilio SMS) initialized.")
        except Exception as exc:
            print(f"[WARN] Twilio initialization failed: {exc}")

    def _is_on_cooldown(self, target_name: str) -> bool:
        now = time.time()
        last_sent = self._last_alert_ts.get(target_name, 0.0)
        if (now - last_sent) < self.cooldown_seconds:
            return True
        self._last_alert_ts[target_name] = now
        return False

    @staticmethod
    def _crop_and_encode_base64(
        frame: np.ndarray,
        box: Tuple[int, int, int, int],
        padding: int = 30,
    ) -> Tuple[np.ndarray, str]:
        """Crop the matched face with padding and compress to JPEG Base64 (~30-60 KB)."""
        h, w = frame.shape[:2]
        top, right, bottom, left = box
        y1 = max(0, top - padding)
        y2 = min(h, bottom + padding)
        x1 = max(0, left - padding)
        x2 = min(w, right + padding)

        crop = frame[y1:y2, x1:x2]
        if crop.size == 0:
            crop = frame

        # Resize crop if excessively large to keep Base64 payload lightweight
        if crop.shape[1] > 320:
            scale = 320.0 / crop.shape[1]
            crop = cv2.resize(crop, (320, int(crop.shape[0] * scale)))

        ok, buffer = cv2.imencode(".jpg", crop, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        b64_str = base64.b64encode(buffer).decode("utf-8") if ok else ""
        return crop, b64_str

    def _save_local_log(
        self,
        timestamp: str,
        target_name: str,
        category: str,
        alert_level: str,
        confidence: float,
        crop: np.ndarray,
    ) -> str:
        safe_name = target_name.replace(" ", "_")
        ts_slug = datetime.now().strftime("%Y%m%d_%H%M%S")
        img_filename = f"{ts_slug}_{safe_name}.jpg"
        img_path = CAPTURES_DIR / img_filename
        cv2.imwrite(str(img_path), crop)

        file_exists = LOCAL_LOG_CSV.exists()
        with open(LOCAL_LOG_CSV, mode="a", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            if not file_exists:
                writer.writerow(
                    [
                        "timestamp",
                        "target_name",
                        "category",
                        "alert_level",
                        "confidence",
                        "camera_id",
                        "location",
                        "image_path",
                    ]
                )
            writer.writerow(
                [
                    timestamp,
                    target_name,
                    category,
                    alert_level,
                    confidence,
                    CAMERA_ID,
                    CAMERA_LOCATION,
                    str(img_path),
                ]
            )
        return str(img_path)

    def dispatch_alert(
        self,
        frame: np.ndarray,
        target_name: str,
        category: str,
        alert_level: str,
        confidence: float,
        box: Tuple[int, int, int, int],
    ) -> Optional[dict]:
        """Trigger cloud upload, local cache, and SMS dispatch if not on cooldown."""
        if self._is_on_cooldown(target_name):
            return None

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        crop, b64_image = self._crop_and_encode_base64(frame, box)

        # Always save locally for Dead-Zone Resilience
        local_img_path = self._save_local_log(
            timestamp, target_name, category, alert_level, confidence, crop
        )

        payload = {
            "timestamp": timestamp,
            "target_name": target_name,
            "category": category,
            "alert_level": alert_level,
            "confidence": confidence,
            "camera_id": CAMERA_ID,
            "location": CAMERA_LOCATION,
            "image_base64": b64_image,
            "local_image_path": local_img_path,
        }

        # Push lightweight Base64 evidence to Firebase RTDB
        if self._firebase_ref is not None:
            try:
                self._firebase_ref.push(payload)
                print(f"[CLOUD SYNC] Pushed evidence for {target_name} ({len(b64_image) // 1024} KB).")
            except Exception as exc:
                print(f"[WARN] Cloud push failed ({exc}). Evidence safely cached locally.")

        # Fire Twilio SMS (Hermes Protocol)
        if self._twilio_client is not None:
            sms_body = (
                f"ARTEMIS {alert_level}: {target_name} ({category.replace('_', ' ').title()}) "
                f"spotted at {CAMERA_LOCATION} [{CAMERA_ID}] | Confidence: {confidence}% | {timestamp}"
            )
            try:
                msg = self._twilio_client.messages.create(
                    body=sms_body,
                    from_=TWILIO_PHONE_NUMBER,
                    to=POLICE_DISPATCH_NUMBER,
                )
                print(f"[HERMES SMS] Alert dispatched (SID: {msg.sid}).")
            except Exception as exc:
                print(f"[WARN] Twilio SMS dispatch failed: {exc}")

        print(f"[ALERT] {alert_level} | {target_name} ({confidence}%) logged at {timestamp}")
        return payload
