# 🛡️ Project Artemis

**Hybrid Edge-Cloud Biometric Security Network for Missing Persons & Public Safety**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Edge%20CV-green?logo=opencv&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Command%20Center-FF4B4B?logo=streamlit&logoColor=white)
![Firebase](https://img.shields.io/badge/Firebase-RTDB%20Sync-FFCA28?logo=firebase&logoColor=black)
![Twilio](https://img.shields.io/badge/Twilio-SMS%20Dispatch-F22F46?logo=twilio&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey.svg)

*Built by **Team Hephaestus** — Praveen R, Kishor S, Naveen Kumar G, Risheeven D*  
*University College of Engineering, BIT Campus, Anna University, Tiruchirappalli*

---

## 🚨 The Problem: Passive Surveillance

Traditional city-wide CCTV networks are strictly **passive**. Streaming 24/7 high-definition video to central cloud servers consumes massive bandwidth, introduces high latency, raises citizen privacy concerns, and forces manual review *after* a crime has occurred or a missing person case has crossed the critical 48-hour window.

## 💡 The Solution: Active Edge Intelligence

**Project Artemis** transforms existing, low-cost IP/RTSP cameras into an **active, decentralized AI tracking grid** through **Frugal Retrofitting**. Instead of streaming heavy video continuously to the cloud, the local edge node (**The Aegis Box** running the **Argus AI Engine**) computes 128-dimensional facial embeddings locally and transmits *only* a lightweight, Base64-compressed evidence frame when a mathematical match is confirmed—reducing network payload from gigabytes to kilobytes.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    A[📷 Existing IP / RTSP Camera] -->|Local LAN Stream| B[🧠 Aegis Edge Node<br/>Argus AI Engine<br/>OpenCV + dlib 128-D]
    B -->|Unmatched Frames| X[🗑️ Discarded Immediately<br/>Volatile RAM Only]
    B -->|Match Verified<br/>Base64 Evidence ~50KB| C[(☁️ Firebase RTDB<br/>Bandwidth-Bypass)]
    B -.->|Offline Fallback| L[(💾 Local CSV &<br/>Captures Cache)]
    C -->|Real-Time Evidence Feed| D[🖥️ Streamlit Police<br/>Command Center]
    B -->|Hermes Protocol| E[📱 Twilio SMS Dispatch<br/>Beat Officer Alert]
    D -->|Zero-Code Target Upload| B
```

### 4-Stage Pipeline
1. **The Aegis Box / Argus AI Engine (`src/engine.py`, `src/camera.py`):**  
   Intercepts webcam, mobile IP webcam, or RTSP streams and dynamically rescales frames (`0.25x`) to prevent thermal throttling while extracting 128-D facial vectors and calculating Euclidean distance in real time.
2. **Zero-Code Command Center (`dashboard/app.py`):**  
   A localized Streamlit web portal where law enforcement officers can deploy new missing person or fugitive profiles from any browser without touching code, while monitoring incoming live evidence feeds.
3. **Bandwidth-Bypass Protocol (`src/alerting.py`):**  
   Compresses *only* the cropped matched evidence frame into Base64 text (~50 KB) and pushes match metadata (Target Name, Alert Level, Camera ID, Timestamp) to Firebase Realtime Database.
4. **The Hermes Protocol (`src/alerting.py`):**  
   Automated Twilio SMS integration that routes instant alerts directly to beat officers' smartphones the moment a match is verified, with built-in cooldown throttling to prevent alert storms.

---

## ✨ Key Features & Ethics

- **Dual-Purpose Compartmentalization:** Concurrently scans a single camera feed for **Missing Persons (`GREEN_ALERT`)** and **Wanted Criminals (`RED_ALERT`)**.
- **Privacy-First (Ephemeral Processing):** Video frames of unmatched citizens stay in volatile RAM for a fraction of a second and are immediately discarded—zero bulk video retention.
- **Human-in-the-Loop Verification:** Every alert includes a live cropped evidence frame for officer verification before field action, mitigating false positives.
- **Dead-Zone Resilient:** If cloud connectivity drops, the edge node continues scanning offline and automatically logs sightings to `logs/sightings.csv` and `captures/`.

---

## 📂 Repository Structure

```text
project-artemis/
├── src/
│   ├── __init__.py
│   ├── config.py             # Environment & threshold configuration
│   ├── engine.py             # Argus AI Engine (128-D facial vectorization & matching)
│   ├── alerting.py           # Hermes Protocol (Firebase RTDB + Twilio SMS + Offline fallback)
│   └── camera.py             # Edge Node live video loop (Webcam / IP Cam / RTSP)
├── dashboard/
│   └── app.py                # Zero-Code Streamlit Police Command Center
├── database/
│   ├── missing_persons/      # Target photos -> Triggers GREEN_ALERT
│   └── wanted_criminals/     # Target photos -> Triggers RED_ALERT
├── captures/                 # Local evidence snapshots (gitignored)
├── logs/                     # Local offline CSV logs (gitignored)
├── docs/
│   └── ARCHITECTURE.md       # Deep-dive system design & hardware roadmap
├── .env.example              # Template for API keys & camera configuration
├── .gitignore
├── requirements.txt
├── LICENSE
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone & Create Virtual Environment
```bash
git clone https://github.com/praveenrp23/project-artemis.git
cd project-artemis

python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 2. Install Dependencies
> **Note:** `face_recognition` requires `dlib` (which needs CMake and a C++ compiler on Windows, or prebuilt wheels).

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
```bash
cp .env.example .env
```
Open `.env` and set your camera source (`0` for laptop webcam, or an RTSP/HTTP IP camera URL). Firebase and Twilio credentials are optional—if left blank, Artemis runs cleanly in **Offline / Local Mode**.

### 4. Add Target Profiles
Drop clear, front-facing `.jpg` or `.png` images into:
- `database/missing_persons/` (e.g., `John_Doe.jpg`)
- `database/wanted_criminals/` (e.g., `Jane_Smith.jpg`)

*(Or upload them directly through the Streamlit Command Center!)*

### 5. Run the System
Open two terminals (with `venv` activated):

**Terminal 1 — Launch the Edge AI Scanner:**
```bash
python -m src.camera
```

**Terminal 2 — Launch the Police Command Center:**
```bash
streamlit run dashboard/app.py
```

---

## 🗺️ Hardware & Production Roadmap

- **Phase 1 (Current — TRL-4 Software PoC):** Standard consumer laptop + webcam/IP camera running OpenCV, dlib, Streamlit, Firebase RTDB, and Twilio.
- **Phase 2 (Edge Hardware Prototyping):** Hub-and-Spoke deployment using ESP32-CAM nodes streaming to a Raspberry Pi 5 / Jetson Nano edge hub.
- **Phase 3 (City-Scale Retrofit):** Commercial Off-The-Shelf (COTS) NPU-accelerated edge units (Rockchip RK3588 / Google Coral TPU / Hailo-8) retrofitted onto existing municipal RTSP CCTV networks, with TRAI DLT-compliant SMS gateways for Indian law enforcement.
- **Phase 4 (Multi-Modal Triage):** Concurrent vehicle deceleration physics for automated road-accident detection and emergency ambulance dispatch.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for full technical details.

---

## 📄 License

This project is licensed under the MIT License — see the [`LICENSE`](LICENSE) file for details.
