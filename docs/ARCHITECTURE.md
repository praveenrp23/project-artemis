# 🏗️ Project Artemis — Technical Architecture & Design Decisions

## 1. Why Hybrid Edge-Cloud (Instead of Pure Cloud)?

| Metric | Traditional Cloud CCTV | Project Artemis (Hybrid Edge-Cloud) |
| :--- | :--- | :--- |
| **Network Bandwidth** | 24/7 HD video upload (GBs/day per camera) | ~50 KB Base64 JPEG *only* on verified match |
| **Latency** | High (dependent on uplink congestion) | Sub-second local inference (~30 FPS) |
| **Privacy** | Raw footage of citizens stored on external servers | Ephemeral RAM processing; unmatched frames deleted immediately |
| **Scalability** | Central server bottlenecks as cameras scale | Decentralized; each Aegis Box adds independent compute |
| **Dead-Zone Resilience** | Fails completely if internet drops | Continues offline detection and caches logs locally |

---

## 2. Bandwidth-Bypass Protocol

Rather than paying for cloud video ingestion or object storage egress during early deployment:
1. When `ArgusEngine` confirms a match (`Euclidean distance <= tolerance`), `HermesNotifier` crops the bounding box with a `30px` margin.
2. The cropped face is resized to `<= 320px` width and JPEG-compressed (`quality=80`).
3. The binary buffer is encoded into a Base64 string (~30–60 KB) and pushed directly into Firebase Realtime Database alongside JSON metadata.
4. The Streamlit Command Center decodes the Base64 string on the fly for instant visual verification.

---

## 3. Frugal Retrofitting & Hardware Roadmap

Municipalities in Tier-2 and Tier-3 Indian cities cannot afford to replace thousands of existing CCTV cameras with proprietary AI hardware. Artemis is designed as a **drop-in retrofit**:

- **Phase 1 (TRL-4 Software PoC):** Consumer laptop running `src/camera.py` connected to existing RTSP/IP cameras over LAN.
- **Phase 2 (Hub-and-Spoke MVP):** Low-cost ESP32-CAM spokes streaming MJPEG over local Wi-Fi to a Raspberry Pi 5 edge hub.
- **Phase 3 (Production Aegis Box):** Dedicated COTS System-on-Modules (SoMs) with hardware NPU/TPU acceleration (**Rockchip RK3588**, **Google Coral TPU**, or **NVIDIA Jetson Orin Nano**) for multi-channel RTSP decoding without thermal throttling.

---

## 4. Regulatory & Ethical Safeguards (India Context)

- **Ephemeral Processing:** Unmatched faces are never written to disk or transmitted over the network.
- **Human-in-the-Loop:** Automated alerts are advisory; beat officers verify the cropped evidence frame before taking field action.
- **TRAI DLT Compliance:** For state-level production deployment in India, Twilio/SMS templates must be registered under TRAI's Distributed Ledger Technology (DLT) framework for government/emergency messaging.
