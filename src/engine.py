"""Argus AI Engine: Local 128-D facial encoding and real-time matching."""

from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

import cv2
import face_recognition
import numpy as np

from src.config import (
    DATABASE_DIR,
    FRAME_SCALE,
    MATCH_TOLERANCE,
)

SUPPORTED_EXTENSIONS = (".jpg", ".jpeg", ".png")

CATEGORY_META = {
    "missing_persons": {
        "alert_level": "GREEN_ALERT",
        "label": "Missing Person",
        "bgr_color": (0, 200, 255),  # Amber/Yellow-Gold in BGR for visibility
    },
    "wanted_criminals": {
        "alert_level": "RED_ALERT",
        "label": "Wanted Criminal",
        "bgr_color": (0, 0, 255),  # Red in BGR
    },
}


@dataclass
class DetectionResult:
    name: str
    category: str
    alert_level: str
    confidence: float
    box: Tuple[int, int, int, int]  # (top, right, bottom, left) in original frame coords
    bgr_color: Tuple[int, int, int]
    is_match: bool


class ArgusEngine:
    """Frugal Edge AI facial recognition engine using dlib 128-D embeddings."""

    def __init__(
        self,
        database_dir: Path = DATABASE_DIR,
        frame_scale: float = FRAME_SCALE,
        tolerance: float = MATCH_TOLERANCE,
    ) -> None:
        self.database_dir = Path(database_dir)
        self.frame_scale = frame_scale
        self.tolerance = tolerance

        self.known_encodings: List[np.ndarray] = []
        self.known_names: List[str] = []
        self.known_categories: List[str] = []

        self.load_database()

    def load_database(self) -> int:
        """Encode all target photos from dual-purpose folders into local RAM."""
        self.known_encodings.clear()
        self.known_names.clear()
        self.known_categories.clear()

        for category in ("missing_persons", "wanted_criminals"):
            folder = self.database_dir / category
            if not folder.exists():
                continue

            for file_path in sorted(folder.iterdir()):
                if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    continue

                target_name = file_path.stem.replace("_", " ").strip()
                try:
                    image = face_recognition.load_image_file(str(file_path))
                    encodings = face_recognition.face_encodings(image)
                    if not encodings:
                        print(f"[WARN] No clear face detected in {file_path.name}; skipping.")
                        continue

                    self.known_encodings.append(encodings[0])
                    self.known_names.append(target_name)
                    self.known_categories.append(category)
                    print(f"[ENCODED] {target_name} -> {category.upper()}")
                except Exception as exc:
                    print(f"[ERROR] Failed to encode {file_path.name}: {exc}")

        print(f"[INFO] Argus Engine ready with {len(self.known_encodings)} target profile(s).")
        return len(self.known_encodings)

    def scan_frame(self, frame: np.ndarray) -> List[DetectionResult]:
        """Downscale frame to prevent thermal throttling and match faces locally."""
        inv_scale = int(round(1.0 / self.frame_scale))
        small_frame = cv2.resize(frame, (0, 0), fx=self.frame_scale, fy=self.frame_scale)
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        face_locations = face_recognition.face_locations(rgb_small_frame, model="hog")
        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

        results: List[DetectionResult] = []

        for (top, right, bottom, left), encoding in zip(face_locations, face_encodings):
            # Scale coordinates back to original frame dimensions
            orig_box = (
                top * inv_scale,
                right * inv_scale,
                bottom * inv_scale,
                left * inv_scale,
            )

            name = "Unknown Citizen"
            category = "unknown"
            alert_level = "NONE"
            confidence = 0.0
            bgr_color = (0, 200, 0)  # Green for unmatched citizen
            is_match = False

            if self.known_encodings:
                distances = face_recognition.face_distance(self.known_encodings, encoding)
                best_idx = int(np.argmin(distances))
                best_distance = float(distances[best_idx])

                if best_distance <= self.tolerance:
                    name = self.known_names[best_idx]
                    category = self.known_categories[best_idx]
                    meta = CATEGORY_META[category]
                    alert_level = meta["alert_level"]
                    bgr_color = meta["bgr_color"]
                    confidence = round(max(0.0, (1.0 - best_distance) * 100.0), 1)
                    is_match = True

            results.append(
                DetectionResult(
                    name=name,
                    category=category,
                    alert_level=alert_level,
                    confidence=confidence,
                    box=orig_box,
                    bgr_color=bgr_color,
                    is_match=is_match,
                )
            )

        return results
