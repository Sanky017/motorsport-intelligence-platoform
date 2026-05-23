
# 🏎️ Motorsport Intelligence Platform (F1 Pro-HUD)

An optimized, full-grid F1 telemetry visualization command station and strategy stream engine built using **Python**, **CustomTkinter**, and **FastF1**. The platform pulls real-time session coordinates and telemetry packets to map driver pathways while concurrently running data-logging sequences for automated race strategy recaps.

---

## 🛠️ Key Architectural Features

* **⚡ 4GB Safe-Slicing Matrix:** Engineered to run smoothly on lower-spec hardware. Telemetry streams are downcast directly into `float32` numpy arrays and raw session data objects are aggressively purged (`gc.collect()`) before rendering, cutting the memory footprint by up to 50%.
* **🏁 Dynamic Timing Tower:** A scrollable live leaderboard tracking all drivers simultaneously. Handles automated sector micro-flashing, active DRS state checking, and real-time interval delta calculations relative to the race leader.
* **🎙️ Strategy Recording Engine:** Captures multi-driver telemetry snapshots at regular intervals. Seamlessly intercepts unexpected application termination (`WM_DELETE_WINDOW`) to cleanly dump compiled run-recap summaries without data loss.
* **🌧️ Live Simulation Injection:** Allows manual flag overrides (Safety Car/Virtual Safety Car velocity limiting loops) and dynamic rain risk matrix updates directly from the HUD controller.

---

## 🚀 Getting Started

### Prerequisites
Make sure you have your virtual environment activated.

### Installation
1. Clone the repository:
   ```bash
   git clone [https://github.com/Sanky017/motorsport-intelligence-platoform.git](https://github.com/Sanky017/motorsport-intelligence-platoform.git)
   cd motorsport-intelligence-platoform

```

2. Install the required dependencies:
```bash
pip install -r requirements.txt

```

### Running the HUD

Launch the main engine loop:

```bash
python main.py

```

---

## 🎮 Controls & Interface

* `[SPACE]` — Toggle Play / Pause simulation stream.
* `[R]` — Online the recording engine core to log live telemetry packets.
* `[S]` — Conclude simulation, stop recording, and export the strategy recap log.

```

