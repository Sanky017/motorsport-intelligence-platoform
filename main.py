import os
import tkinter as tk
import customtkinter as ctk
import fastf1
import numpy as np
import random
import gc
from summarizer import TelemetryDataLogger

ctk.set_appearance_mode("Dark")

print("📡 INITIALIZING FULL-GRID TELEMETRY ENGINE CORE...")
session = fastf1.get_session(2024, 'Monaco', 'Q')
session.load(telemetry=True, laps=True, weather=False)

# DYNAMICALLY GRAB ALL DRIVERS PRESENT ON THE GRID
all_grid_drivers = session.laps['Driver'].unique().tolist()
print(f"🏎️ DETECTED {len(all_grid_drivers)} DRIVERS. ENGAGING 4GB SAFE-SLICING MATRIX...")

# 🛠️ HARDWARE OPTIMIZATION 1: Coarser 0.5s intervals keeps RAM footprint ultra-low
time_grid = np.arange(0, 90, 0.5, dtype=np.float32)
driver_paths = {}

# Premium F1 Team Color Palette Matrix
team_colors = {
    'VER': '#005AFF', 'PER': '#005AFF', 'HAM': '#00FFD7', 'RUS': '#00FFD7',
    'LEC': '#FF0A0A', 'SAI': '#FF0A0A', 'NOR': '#FF7800', 'PIA': '#FF7800',
    'ALO': '#00B48C', 'STR': '#00B48C', 'ALB': '#0082FF', 'SAR': '#0082FF',
    'GAS': '#FF64B4', 'OCO': '#FF64B4', 'TSU': '#2B4562', 'RIC': '#2B4562',
    'HUL': '#FF8700', 'MAG': '#FF8700', 'BOTTAS': '#C28251', 'ZHO': '#800000'
}
compounds = ['S', 'M', 'H']

for i, driver in enumerate(all_grid_drivers):
    try:
        lap = session.laps.pick_drivers(driver).pick_fastest()
        if lap.empty: continue
        
        # 🛠️ HARDWARE OPTIMIZATION 2: Query only the bare minimum columns needed
        tel = lap.get_telemetry()[['Time', 'X', 'Y', 'Speed', 'Throttle', 'Brake']]
        seconds = tel['Time'].dt.total_seconds().to_numpy()
        stagger_shift = (i * 12) % len(time_grid)  # Naturally scatter all 20 cars across Monaco
        
        # Downcast straight away to float32 arrays to save up to 50% internal memory slots
        driver_paths[driver] = {
            'x': np.roll(np.interp(time_grid, seconds, tel['X'].to_numpy()), stagger_shift).astype(np.float32),
            'y': np.roll(np.interp(time_grid, seconds, tel['Y'].to_numpy()), stagger_shift).astype(np.float32),
            'speed': np.roll(np.interp(time_grid, seconds, tel['Speed'].to_numpy()), stagger_shift).astype(np.float32),
            'throttle': np.roll(np.interp(time_grid, seconds, tel['Throttle'].to_numpy()), stagger_shift).astype(np.float32),
            'brake': np.roll(np.interp(time_grid, seconds, tel['Brake'].to_numpy()), stagger_shift).astype(np.float32),
            'meta': {
                'color': team_colors.get(driver, '#969696'),
                'tyre': random.choice(compounds)
            }
        }
    except Exception:
        continue

# 🛠️ HARDWARE OPTIMIZATION 3: Absolute destruction of heavy raw data structures before rendering
del session
gc.collect()

sample_driver = list(driver_paths.keys())[0]
global_track_x = driver_paths[sample_driver]['x']
global_track_y = driver_paths[sample_driver]['y']

class FullGridRaceControl(ctk.CTk):
    def __init__(self, tx, ty):
        super().__init__()
        self.track_x, self.track_y = tx, ty
        
        self.title("PRO-HUD F1 ALL-DRIVER COMMAND STATION")
        self.geometry("1550x920")
        self.configure(fg_color="#020204")
        
        self.logger = TelemetryDataLogger()
        self.frame_index = 0
        self.is_paused = True
        self.flag_state = "GREEN"
        self.rain_prob = 5
        
        self.build_ui_architecture()
        
        # INTERCEPT TERMINATION PROTOCOL TO SAVE EARLY RUNS cleanly
        self.protocol("WM_DELETE_WINDOW", self.on_close_clean_dump)
        self.update_loop()

    def build_ui_architecture(self):
        # --- TOP HUD ---
        self.top_hud = ctk.CTkFrame(self, height=50, fg_color="#06060A", corner_radius=0, border_width=1, border_color="#0F0F16")
        self.top_hud.pack(side="top", fill="x")
        
        self.lbl_flag = ctk.CTkLabel(self.top_hud, text="🟢 TRACK CONDITIONS: GREEN FLAG", font=("Segoe UI", 12, "bold"), text_color="#00FF88")
        self.lbl_flag.pack(side="left", padx=20)
        
        self.lbl_rain = ctk.CTkLabel(self.top_hud, text="🌧️ RAIN RISK: 5%", font=("Segoe UI", 11, "bold"), text_color="#3498DB")
        self.lbl_rain.pack(side="left", padx=30)
        
        self.lbl_time = ctk.CTkLabel(self.top_hud, text="SESSION LAP TIME: 00:00.0s", font=("Consolas", 12, "bold"), text_color="#FFB300")
        self.lbl_time.pack(side="right", padx=20)

        # --- SCROLLABLE SIDEBAR TIMING TOWER FOR ALL 20 DRIVERS ---
        self.sidebar = ctk.CTkFrame(self, width=350, fg_color="#040406", corner_radius=0, border_width=1, border_color="#0D0D14")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        
        ctk.CTkLabel(self.sidebar, text="LIVE TIMING LEADERBOARD", font=("Segoe UI", 13, "bold"), text_color="#7F7F8C").pack(pady=10, padx=15, anchor="w")
        
        # 🛠️ HARDWARE OPTIMIZATION 4: Use an explicit scrollable container frame to manage the huge list cleanly
        self.scroll_tower = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent", border_width=0)
        self.scroll_tower.pack(fill="both", expand=True, padx=2, pady=2)
        
        self.tower_rows = {}
        for idx in range(len(driver_paths.keys())):
            row = ctk.CTkFrame(self.scroll_tower, fg_color="#08080C", height=32, corner_radius=3, border_width=1, border_color="#12121A")
            row.pack(fill="x", padx=4, pady=2)
            row.pack_propagate(False)
            
            t_bar = ctk.CTkFrame(row, width=4, fg_color="#969696")
            t_bar.pack(side="left", fill="y")
            
            name_lbl = ctk.CTkLabel(row, text="---", font=("Segoe UI", 11, "bold"), text_color="#FFFFFF")
            name_lbl.pack(side="left", padx=8)
            
            tyre_lbl = ctk.CTkLabel(row, text="[-]", font=("Consolas", 10, "bold"), text_color="#FFFFFF")
            tyre_lbl.pack(side="left", padx=2)
            
            drs_lbl = ctk.CTkLabel(row, text="DRS", font=("Consolas", 8, "bold"), fg_color="#0F0F14", text_color="#2A2A33", corner_radius=2, width=28)
            drs_lbl.pack(side="left", padx=4)
            
            gap_lbl = ctk.CTkLabel(row, text="INTERVAL", font=("Consolas", 10), text_color="#7F7F8C", width=75, anchor="e")
            gap_lbl.pack(side="right", padx=10)
            
            sec_f = ctk.CTkFrame(row, fg_color="transparent", width=55, height=14)
            sec_f.pack(side="right", padx=2)
            sec_f.pack_propagate(False)
            boxes = [ctk.CTkFrame(sec_f, width=12, height=9, fg_color="#14141F", corner_radius=1) for _ in range(3)]
            for b in boxes: b.pack(side="left", padx=1)
            
            self.tower_rows[idx] = {'frame': row, 't_bar': t_bar, 'gap': gap_lbl, 'drs': drs_lbl, 'boxes': boxes, 'pos_lbl': name_lbl, 'tyre_lbl': tyre_lbl}

        # --- FOOTER ---
        self.footer = ctk.CTkFrame(self, height=150, fg_color="#040406", corner_radius=0, border_width=1, border_color="#0D0D14")
        self.footer.pack(side="bottom", fill="x")
        self.footer.pack_propagate(False)
        
        self.slider_frame = ctk.CTkFrame(self.footer, fg_color="transparent", height=30)
        self.slider_frame.pack(side="top", fill="x", padx=10, pady=2)
        
        self.lap_slider = ctk.CTkSlider(self.slider_frame, from_=0, to=len(time_grid)-1, number_of_steps=len(time_grid), command=self.handle_slider_shift, fg_color="#14141F", progress_color="#FF3E6C")
        self.lap_slider.pack(side="left", fill="x", expand=True, padx=15)
        self.lap_slider.set(0)
        
        self.f_col1 = ctk.CTkFrame(self.footer, fg_color="#06060A", border_width=1, border_color="#101018")
        self.f_col1.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        ctk.CTkLabel(self.f_col1, text="🎙️ RACE TELEMETRY STRATEGIST HUB", font=("Segoe UI", 9, "bold"), text_color="#525266").pack(anchor="w", padx=10, pady=2)
        
        self.lbl_commentary = ctk.CTkLabel(self.f_col1, text="Grid locked. [SPACE] Play/Pause | [R] Record Stream | [S] Save Log", font=("Segoe UI", 12), text_color="#9A9A1A", justify="left")
        self.lbl_commentary.pack(anchor="w", padx=10, pady=4)
        
        self.lbl_radio = ctk.CTkLabel(self.f_col1, text="📻 RADIO TRANSCRIPT FEED: Standing by...", font=("Consolas", 10, "italic"), text_color="#D35400")
        self.lbl_radio.pack(anchor="w", padx=10, pady=1)

        self.f_col2 = ctk.CTkFrame(self.footer, fg_color="#06060A", border_width=1, border_color="#101018", width=340)
        self.f_col2.pack(side="right", fill="both", padx=5, pady=5)
        self.f_col2.pack_propagate(False)
        
        ctk.CTkLabel(self.f_col2, text="MANUAL FLAG INJECTIONS", font=("Segoe UI", 9, "bold"), text_color="#525266").pack(pady=2)
        btn_f = ctk.CTkFrame(self.f_col2, fg_color="transparent")
        btn_f.pack(fill="x", padx=5)
        
        ctk.CTkButton(btn_f, text="DEPLOY SC", font=("Segoe UI", 10, "bold"), fg_color="#7E6000", hover_color="#9E7B00", width=90, command=lambda: self.set_track_state("SC")).pack(side="left", padx=2, expand=True)
        ctk.CTkButton(btn_f, text="DEPLOY VSC", font=("Segoe UI", 10, "bold"), fg_color="#5A188F", hover_color="#7622BD", width=90, command=lambda: self.set_track_state("VSC")).pack(side="left", padx=2, expand=True)
        ctk.CTkButton(btn_f, text="CLEAR", font=("Segoe UI", 10, "bold"), fg_color="#1B5E20", hover_color="#2E7D32", width=90, command=lambda: self.set_track_state("GREEN")).pack(side="left", padx=2, expand=True)
        ctk.CTkButton(self.f_col2, text="INJECT RAIN SIMULATION MATRIX", font=("Segoe UI", 11, "bold"), fg_color="#1F3A60", hover_color="#2C5282", text_color="#E2E2E8", command=self.inject_rain_matrix, height=24).pack(pady=8, fill="x", padx=14)

        self.canvas = tk.Canvas(self, bg="#020204", bd=0, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.bind("<space>", lambda e: self.toggle_playback())
        self.bind("<r>", lambda e: self.trigger_start_record())
        self.bind("<s>", lambda e: self.trigger_stop_record())

    def toggle_playback(self):
        self.is_paused = not self.is_paused

    def trigger_start_record(self):
        self.logger.start_recording()
        self.lbl_flag.configure(text="🔴 RECORDING ENGINE CORE ONLINED", text_color="#FF0055")

    def trigger_stop_record(self):
        self.logger.stop_recording()
        self.set_track_state(self.flag_state)
        
        print("\n🏁 SIMULATION CONCLUDED. COMPILING RACE STRATEGY RECAP...")
        summary = self.logger.get_summary()
        print(summary)
        
        self.lbl_commentary.configure(
            text="💾 RACE REC-LOG EXPORTED COMPLETED! Check terminal or folder for telemetry summary.", 
            text_color="#00FF88"
        )

    def on_close_clean_dump(self):
        if self.logger.is_recording:
            print("\n⚠️ WINDOW TERMINATED DURING ACTIVE STREAM. SAVING RUN RECAP LOGS...")
            self.logger.stop_recording()
            print(self.logger.get_summary())
        self.destroy()

    def handle_slider_shift(self, value):
        self.frame_index = int(float(value))
        if self.is_paused:
            self.update_loop_core_logic()

    def set_track_state(self, state):
        self.flag_state = state
        if state == "SC": self.lbl_flag.configure(text="🟡 FLAG STATUS: SAFETY CAR", text_color="#FFCC00")
        elif state == "VSC": self.lbl_flag.configure(text="🟡 FLAG STATUS: VSC DEPLOYED", text_color="#D4AC0D")
        else: self.lbl_flag.configure(text="🟢 FLAG STATUS: TRACK CLEAR", text_color="#00FF88")

    def inject_rain_matrix(self):
        self.rain_prob = min(100, self.rain_prob + 25)
        lbl_color = "#E74C3C" if self.rain_prob > 50 else "#3498DB"
        self.lbl_rain.configure(text=f"🌧️ RAIN RISK: {self.rain_prob}%", text_color=lbl_color)  

    def scale_coords(self, x, y, canvas_w, canvas_h):
        pad = 50
        scale_x = pad + (x - min(self.track_x)) / (max(self.track_x) - min(self.track_x)) * (canvas_w - 2 * pad)
        scale_y = pad + (max(self.track_y) - y) / (max(self.track_y) - min(self.track_y)) * (canvas_h - 2 * pad)
        return scale_x, scale_y

    def update_loop(self):
        if not self.is_paused:
            self.update_loop_core_logic()
            self.frame_index = (self.frame_index + 1) % len(time_grid)
            self.lap_slider.set(self.frame_index)
        self.after(50, self.update_loop)

    def update_loop_core_logic(self):
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_w < 20 or canvas_h < 20: return
        
        self.canvas.delete("all")
        
        for x in range(0, canvas_w, 120): self.canvas.create_line(x, 0, x, canvas_h, fill="#06060A")
        for y in range(0, canvas_h, 120): self.canvas.create_line(0, y, canvas_w, y, fill="#06060A")
        
        points = []
        for i in range(0, len(self.track_x), 2): 
            px, py = self.scale_coords(self.track_x[i], self.track_y[i], canvas_w, canvas_h)
            points.extend([px, py])
        self.canvas.create_line(points, fill="#101018", width=4, joinstyle="round")
        
        current_cars = []
        progress_ratio = self.frame_index / len(time_grid)
        active_sector = 0 if progress_ratio < 0.33 else (1 if progress_ratio < 0.66 else 2)
        
        for drv, path in driver_paths.items():
            speed = path['speed'][self.frame_index]
            if self.flag_state == "SC": speed = min(speed, 70.0) + random.uniform(-1, 1)
            elif self.flag_state == "VSC": speed = min(speed, 105.0) + random.uniform(-1, 1)
                
            current_cars.append({
                'name': drv, 'x': path['x'][self.frame_index], 'y': path['y'][self.frame_index],
                'speed': speed, 'throttle': path['throttle'][self.frame_index],
                'brake': path['brake'][self.frame_index], 'meta': path['meta']
            })
            
        current_cars.sort(key=lambda x: x['speed'], reverse=True)
        serializable_state = []
        
        for position_idx, car in enumerate(current_cars):
            cx, cy = self.scale_coords(car['x'], car['y'], canvas_w, canvas_h)
            glow_c = "#FF0055" if car['brake'] > 45 else ("#00FF88" if car['throttle'] > 75 else "#FFFFFF")
            
            self.canvas.create_oval(cx-6, cy-6, cx+6, cy+6, fill=car['meta']['color'], outline=glow_c, width=1.5)
            self.canvas.create_text(cx+20, cy, text=car['name'], fill="#FFFFFF", font=("Segoe UI", 8, "bold"))
            
            if position_idx in self.tower_rows:
                drv_ui = self.tower_rows[position_idx]
                drv_ui['pos_lbl'].configure(text=f"P{position_idx+1:02d} {car['name']}")
                drv_ui['t_bar'].configure(fg_color=car['meta']['color'])
                
                t_type = car['meta']['tyre']
                drv_ui['tyre_lbl'].configure(text=f"[{t_type}]", text_color="#E74C3C" if t_type=='S' else "#F1C40F")
                
                if position_idx == 0:
                    drv_ui['gap'].configure(text="LEADER", text_color="#FFB300")
                else:
                    simulated_delta = (position_idx * 0.382) + (car['brake'] * 0.003)
                    drv_ui['gap'].configure(text=f"+{simulated_delta:.3f}s", text_color="#7F7F8C")
                    
                is_drs = position_idx > 0 and car['speed'] > 175 and car['brake'] < 5
                drv_ui['drs'].configure(fg_color="#00E5FF" if is_drs else "#0F0F14", text_color="#000000" if is_drs else "#2A2A33")
                
                for s_idx, b_box in enumerate(drv_ui['boxes']):
                    if s_idx == active_sector:
                        b_box.configure(fg_color="#BD00FF" if position_idx == 0 else "#00FF88")
                    else:
                        b_box.configure(fg_color="#0E0E14")
            
            serializable_state.append({
                'driver': car['name'], 'pos': position_idx + 1, 'speed': int(car['speed']), 'drs': is_drs, 'compound': car['meta']['tyre']
            })

        if self.logger.is_recording and not self.is_paused:
            self.logger.log_packet(float(time_grid[self.frame_index]), serializable_state, self.flag_state)

        self.lbl_time.configure(text=f"SESSION TIME: {time_grid[self.frame_index]:.1f}s")
        lead_car = current_cars[0]
        
        if abs(current_cars[1]['speed'] - lead_car['speed']) < 12:
            self.lbl_commentary.configure(text=f"⚔️ FIELD BATTLE: {current_cars[1]['name']} putting pressure on {lead_car['name']} in Sector {active_sector+1}!", text_color="#FF3E6C")
        else:
            self.lbl_commentary.configure(text=f"🎙️ '{lead_car['name']} maintains the race lead velocity heading down the circuit paths.'", text_color="#FFFFFF")
            
        if self.frame_index % 15 == 0:
            radio_options = [
                f"📻 {lead_car['name']} Radio: 'Pace is comfortable, managing gaps behind.'",
                f"📻 {current_cars[-1]['name']} Radio: 'Encountering dirty air patterns here, losing front downforce.'",
                f"📻 Race Control: 'All track sectors clear. Continue standard race pacing loops.'"
            ]
            self.lbl_radio.configure(text=random.choice(radio_options))

if __name__ == "__main__":
    app = FullGridRaceControl(global_track_x, global_track_y)
    app.mainloop()