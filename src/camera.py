"""Aegis Edge Node: Live video capture and real-time facial recognition loop."""

import cv2

from src.alerting import HermesNotifier
from src.config import CAMERA_ID, CAMERA_SOURCE
from src.engine import ArgusEngine


def run_edge_node() -> None:
    print("==============================================")
    print("   PROJECT ARTEMIS — AEGIS EDGE AI NODE       ")
    print("==============================================")

    engine = ArgusEngine()
    notifier = HermesNotifier()

    print(f"[INFO] Connecting to camera source: {CAMERA_SOURCE} ({CAMERA_ID})")
    cap = cv2.VideoCapture(CAMERA_SOURCE)

    if not cap.isOpened():
        print("[ERROR] Unable to open video stream. Check CAMERA_SOURCE in your .env file.")
        return

    print("[INFO] Stream active. Press 'q' to quit, 'r' to reload target database.")

    process_this_frame = True
    detections = []

    try:
        while True:
            success, frame = cap.read()
            if not success:
                print("[ERROR] Failed to read frame from camera. Exiting.")
                break

            # Process every alternate frame to keep FPS smooth on edge hardware
            if process_this_frame:
                detections = engine.scan_frame(frame)
                for det in detections:
                    if det.is_match:
                        notifier.dispatch_alert(
                            frame=frame,
                            target_name=det.name,
                            category=det.category,
                            alert_level=det.alert_level,
                            confidence=det.confidence,
                            box=det.box,
                        )
            process_this_frame = not process_this_frame

            # Draw bounding boxes on the live preview window
            for det in detections:
                top, right, bottom, left = det.box
                cv2.rectangle(frame, (left, top), (right, bottom), det.bgr_color, 2)

                label = (
                    f"{det.name} ({det.confidence}%) [{det.alert_level}]"
                    if det.is_match
                    else det.name
                )
                cv2.rectangle(frame, (left, bottom - 28), (right, bottom), det.bgr_color, cv2.FILLED)
                cv2.putText(
                    frame,
                    label,
                    (left + 6, bottom - 8),
                    cv2.FONT_HERSHEY_DUPLEX,
                    0.55,
                    (255, 255, 255),
                    1,
                )

            cv2.imshow(f"Project Artemis - {CAMERA_ID}", frame)
            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break
            if key == ord("r"):
                print("[INFO] Reloading target database...")
                engine.load_database()
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("[INFO] Aegis Edge Node shut down cleanly.")


if __name__ == "__main__":
    run_edge_node()
