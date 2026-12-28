"""Zero-Code Police Command Center (Streamlit Dashboard) for Project Artemis."""

import base64
import io
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image

# Ensure project root is on sys.path when launched via `streamlit run dashboard/app.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.config import (
    FIREBASE_CREDENTIALS_PATH,
    FIREBASE_DB_URL,
    LOCAL_LOG_CSV,
    MISSING_PERSONS_DIR,
    WANTED_CRIMINALS_DIR,
)

st.set_page_config(
    page_title="Project Artemis | Police Command Center",
    page_icon="🛡️",
    layout="wide",
)


def fetch_firebase_sightings():
    """Fetch sightings from Firebase RTDB if configured; return None otherwise."""
    if not (FIREBASE_CREDENTIALS_PATH and FIREBASE_DB_URL):
        return None
    cred_path = Path(FIREBASE_CREDENTIALS_PATH)
    if not cred_path.exists():
        return None

    try:
        import firebase_admin
        from firebase_admin import credentials, db

        if not firebase_admin._apps:
            cred = credentials.Certificate(str(cred_path))
            firebase_admin.initialize_app(cred, {"databaseURL": FIREBASE_DB_URL})

        data = db.reference("artemis_sightings").get()
        if not data:
            return []
        records = list(data.values())
        records.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return records
    except Exception as exc:
        st.warning(f"Firebase sync unavailable ({exc}). Showing local offline logs.")
        return None


def main() -> None:
    st.title("🛡️ Project Artemis — Police Command Center")
    st.caption("Hybrid Edge-Cloud Biometric Surveillance & Rapid Dispatch Network")

    # Sidebar: Zero-Code Target Deployment
    with st.sidebar:
        st.header("➕ Deploy New Target")
        st.write("Upload a clear, front-facing photo to add a profile to the edge grid.")

        target_name = st.text_input("Full Name", placeholder="e.g., Arjun Kumar")
        category = st.selectbox(
            "Alert Category",
            options=["missing_persons", "wanted_criminals"],
            format_func=lambda x: (
                "🟢 Missing Person (Green Alert)"
                if x == "missing_persons"
                else "🔴 Wanted Criminal (Red Alert)"
            ),
        )
        uploaded_file = st.file_uploader("Upload Target Photo", type=["jpg", "jpeg", "png"])

        if st.button("Deploy to Edge Node", type="primary", use_container_width=True):
            if not target_name.strip() or uploaded_file is None:
                st.error("Please provide both a name and a clear photo.")
            else:
                dest_dir = (
                    MISSING_PERSONS_DIR
                    if category == "missing_persons"
                    else WANTED_CRIMINALS_DIR
                )
                ext = Path(uploaded_file.name).suffix.lower() or ".jpg"
                safe_filename = f"{target_name.strip().replace(' ', '_')}{ext}"
                save_path = dest_dir / safe_filename

                image = Image.open(uploaded_file).convert("RGB")
                image.save(save_path)
                st.success(f"Deployed **{target_name}** to `{category}`. Press **'r'** in the Edge Scanner to reload.")

        st.divider()
        missing_count = len([p for p in MISSING_PERSONS_DIR.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")])
        wanted_count = len([p for p in WANTED_CRIMINALS_DIR.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")])
        st.metric("Missing Persons Active", missing_count)
        st.metric("Wanted Profiles Active", wanted_count)

    # Main Panel: Live Evidence Feed
    col_header, col_btn = st.columns([5, 1])
    with col_header:
        st.subheader("📡 Live Sighting & Evidence Feed")
    with col_btn:
        if st.button("🔄 Refresh Feed", use_container_width=True):
            st.rerun()

    cloud_records = fetch_firebase_sightings()

    if cloud_records is not None:
        st.info("Connected to **Firebase Realtime Database** (Cloud Bandwidth-Bypass Mode).")
        if not cloud_records:
            st.write("No cloud sightings recorded yet. Waiting for edge node matches...")
        else:
            for rec in cloud_records[:20]:
                with st.container(border=True):
                    c1, c2 = st.columns([1, 3])
                    with c1:
                        b64_img = rec.get("image_base64", "")
                        if b64_img:
                            img_bytes = base64.b64decode(b64_img)
                            st.image(Image.open(io.BytesIO(img_bytes)), caption="Edge Evidence Frame")
                    with c2:
                        badge = "🔴 RED ALERT" if rec.get("alert_level") == "RED_ALERT" else "🟢 GREEN ALERT"
                        st.markdown(f"### {badge} — {rec.get('target_name', 'Unknown')}")
                        st.write(f"**Camera:** `{rec.get('camera_id', 'N/A')}` | **Location:** {rec.get('location', 'N/A')}")
                        st.write(f"**Confidence:** `{rec.get('confidence', 0)}%` | **Timestamp:** `{rec.get('timestamp', 'N/A')}`")
    else:
        st.info("Running in **Local / Offline Mode** (Reading from `logs/sightings.csv`).")
        if not LOCAL_LOG_CSV.exists():
            st.write("No local sightings logged yet. Start `python -m src.camera` to begin scanning.")
            return

        df = pd.read_csv(LOCAL_LOG_CSV)
        if df.empty:
            st.write("Sighting log is currently empty.")
            return

        df = df.iloc[::-1].reset_index(drop=True)
        st.dataframe(
            df[["timestamp", "alert_level", "target_name", "confidence", "camera_id", "location"]],
            use_container_width=True,
        )

        st.subheader("📸 Recent Evidence Snapshots")
        cols = st.columns(3)
        for idx, row in df.head(9).iterrows():
            img_path = Path(str(row["image_path"]))
            with cols[idx % 3]:
                with st.container(border=True):
                    if img_path.exists():
                        st.image(str(img_path), use_container_width=True)
                    st.markdown(f"**{row['target_name']}** (`{row['alert_level']}`)")
                    st.caption(f"{row['timestamp']} | {row['confidence']}%")


if __name__ == "__main__":
    main()
