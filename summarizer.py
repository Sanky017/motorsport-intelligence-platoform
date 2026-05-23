import os
import json
import time

class TelemetryDataLogger:
    def __init__(self):
        self.cache_dir = os.path.join(os.path.dirname(__file__), 'f1_cache')
        os.makedirs(self.cache_dir, exist_ok=True)
        self.db_path = os.path.join(self.cache_dir, "session_replay.json")
        
        self.is_recording = False
        self.session_log = []
        self.start_time = None

    def start_recording(self):
        self.is_recording = True
        self.session_log = []
        self.start_time = time.time()
        print("\n🔴 [RECORDING STARTED] Capturing live grand-prix telemetry matrices...")

    def log_packet(self, elapsed_session_time, current_grid_state, active_flag):
        """Logs high-density data packets with precise delta offsets."""
        if not self.is_recording:
            return
        
        relative_delta = (time.time() - self.start_time) * 1000  # Convert to ms
        
        self.session_log.append({
            "recording_delta_ms": relative_delta,
            "session_time_seconds": elapsed_session_time,
            "track_flag": active_flag,
            "grid_data": current_grid_state
        })

    def stop_recording(self):
        if not self.is_recording:
            return
        self.is_recording = False
        
        with open(self.db_path, 'w') as f:
            json.dump(self.session_log, f, indent=2)
            
        print(f"💾 [RECORDING SAVED] Written data structure to {self.db_path} ({len(self.session_log)} frames compiled)")