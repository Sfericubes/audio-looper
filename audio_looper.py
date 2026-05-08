import tkinter as tk
import sounddevice as sd
import soundfile as sf
import numpy as np
import os
import threading
import time
import math
from datetime import datetime

class AudioLooper:
    def __init__(self, root):
        self.root = root
        self.root.title("Audio Looper")
        self.root.geometry("350x600")
        
        self.temp_file = "temp_audio.wav"
        self.sample_rate = 44100
        self.keep_flag = False
        self.stop_event = threading.Event()
        self.stop_event.set()
        
        self.mode_var = tk.StringVar(value="seconds")
        
        tk.Label(root, text="Recording Duration Mode:", font=("Arial", 10, "bold")).pack(pady=(10, 0))
        self.frame_modes = tk.Frame(root)
        self.frame_modes.pack(pady=5)
        
        tk.Radiobutton(self.frame_modes, text="Seconds", variable=self.mode_var, value="seconds", command=self.toggle_inputs).pack(side=tk.LEFT)
        tk.Radiobutton(self.frame_modes, text="Musical", variable=self.mode_var, value="musical", command=self.toggle_inputs).pack(side=tk.LEFT)

        self.dynamic_frame = tk.Frame(root)
        self.dynamic_frame.pack(pady=5, fill=tk.X)

        self.frame_sec = tk.Frame(self.dynamic_frame)
        tk.Label(self.frame_sec, text="Duration (seconds):").grid(row=0, column=0)
        self.duration_entry = tk.Entry(self.frame_sec, width=10)
        self.duration_entry.insert(0, "5")
        self.duration_entry.grid(row=0, column=1)

        self.frame_mus = tk.Frame(self.dynamic_frame)
        tk.Label(self.frame_mus, text="BPM (Quarter Notes):").grid(row=0, column=0, sticky="e")
        self.bpm_entry = tk.Entry(self.frame_mus, width=10)
        self.bpm_entry.insert(0, "120")
        self.bpm_entry.grid(row=0, column=1)

        tk.Label(self.frame_mus, text="Time Sig (e.g., 7/8):").grid(row=1, column=0, sticky="e")
        self.ts_entry = tk.Entry(self.frame_mus, width=10)
        self.ts_entry.insert(0, "4/4")
        self.ts_entry.grid(row=1, column=1)

        tk.Label(self.frame_mus, text="Bars per Phrase:").grid(row=2, column=0, sticky="e")
        self.bars_entry = tk.Entry(self.frame_mus, width=10)
        self.bars_entry.insert(0, "4")
        self.bars_entry.grid(row=2, column=1)

        tk.Label(self.frame_mus, text="Number of Phrases:").grid(row=3, column=0, sticky="e")
        self.phrases_entry = tk.Entry(self.frame_mus, width=10)
        self.phrases_entry.insert(0, "1")
        self.phrases_entry.grid(row=3, column=1)

        tk.Label(root, text="Delay before recording (seconds):").pack(pady=(10, 0))
        self.rec_delay_entry = tk.Entry(root, width=10)
        self.rec_delay_entry.insert(0, "0")
        self.rec_delay_entry.pack()

        tk.Label(root, text="Delay before playback (seconds):").pack(pady=(5, 0))
        self.play_delay_entry = tk.Entry(root, width=10)
        self.play_delay_entry.insert(0, "2")
        self.play_delay_entry.pack()
        
        self.status_label = tk.Label(root, text="Idle", fg="blue")
        self.status_label.pack(pady=10)

        self.countdown_label = tk.Label(root, text="", font=("Arial", 12, "bold"))
        self.countdown_label.pack(pady=5)
        
        self.record_btn = tk.Button(root, text="Record Loop", command=self.start_process, bg="lightgreen")
        self.record_btn.pack(pady=2)
        
        self.stop_btn = tk.Button(root, text="Stop Loop", command=self.stop_process, bg="lightcoral", state=tk.DISABLED)
        self.stop_btn.pack(pady=2)

        self.keep_btn = tk.Button(root, text="Keep Last Audio", command=self.keep_audio, state=tk.DISABLED)
        self.keep_btn.pack(pady=2)

        self.toggle_inputs()

    def toggle_inputs(self):
        if self.mode_var.get() == "seconds":
            self.frame_mus.pack_forget()
            self.frame_sec.pack()
        else:
            self.frame_sec.pack_forget()
            self.frame_mus.pack()

    def set_widget_state(self, widget, state):
        self.root.after(0, lambda: widget.config(state=state))

    def update_status(self, text, color="black"):
        self.root.after(0, lambda: self.status_label.config(text=text, fg=color))

    def update_countdown(self, text):
        self.root.after(0, lambda: self.countdown_label.config(text=text))

    def start_process(self):
        is_musical = self.mode_var.get() == "musical"
        total_bars = 0

        try:
            if is_musical:
                bpm = float(self.bpm_entry.get())
                
                ts_string = self.ts_entry.get().strip()
                if '/' not in ts_string:
                    raise ValueError("Missing '/' in Time Signature")
                
                ts_parts = ts_string.split('/')
                numerator = float(ts_parts[0].strip())
                denominator = float(ts_parts[1].strip())
                
                if denominator <= 0:
                    raise ValueError("Denominator must be > 0")

                bars_per_phrase = float(self.bars_entry.get())
                phrases = float(self.phrases_entry.get())
                total_bars = bars_per_phrase * phrases
                
                duration = (60.0 / bpm) * numerator * total_bars
            else:
                duration = float(self.duration_entry.get())
                
            rec_delay = float(self.rec_delay_entry.get())
            play_delay = float(self.play_delay_entry.get())
            
        except Exception as e:
            self.update_status(f"Error: {str(e)}", "red")
            return

        self.record_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.stop_event.clear()
        
        threading.Thread(target=self.audio_cycle, args=(duration, rec_delay, play_delay, is_musical, total_bars), daemon=True).start()

    def stop_process(self):
        self.stop_btn.config(state=tk.DISABLED)
        self.stop_event.set()
        self.update_status("Stopping...", "orange")

    def play_tone(self, frequency, duration):
        """Generates and plays a sine wave tone."""
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        tone = 0.5 * np.sin(frequency * t * 2 * np.pi)
        sd.play(tone, self.sample_rate)
        sd.wait()

    def audio_cycle(self, duration, rec_delay, play_delay, is_musical, total_bars):
        try:
            while not self.stop_event.is_set():
                self.keep_flag = False
                self.set_widget_state(self.keep_btn, tk.DISABLED)

                if rec_delay > 0:
                    self.update_status("Pre-recording wait...", "orange")
                    start_rec_wait = time.time()
                    while time.time() - start_rec_wait < rec_delay:
                        if self.stop_event.is_set():
                            break
                        rem = rec_delay - (time.time() - start_rec_wait)
                        self.update_countdown(f"Starting in: {math.ceil(rem)}s")
                        self.stop_event.wait(0.1)
                    self.update_countdown("")

                if self.stop_event.is_set(): break

                # Start indicator tone: 1000 Hz, 0.15s
                self.play_tone(1000, 0.15)

                self.update_status("Recording...", "red")
                recording = sd.rec(int(duration * self.sample_rate), samplerate=self.sample_rate, channels=1)
                
                start_time = time.time()
                while True:
                    elapsed = time.time() - start_time
                    remaining = duration - elapsed
                    
                    if remaining <= 0 or self.stop_event.is_set():
                        break
                        
                    if is_musical:
                        bars_remaining = math.ceil((remaining / duration) * total_bars)
                        self.update_countdown(f"Bars left: {bars_remaining}")
                    else:
                        self.update_countdown(f"Time left: {math.ceil(remaining)}s")
                    
                    self.stop_event.wait(0.1)

                sd.stop()
                self.update_countdown("")
                
                # End indicator tone: 500 Hz, 0.15s
                self.play_tone(500, 0.15)
                
                if self.stop_event.is_set(): break
                
                sf.write(self.temp_file, recording, self.sample_rate)
                
                if play_delay > 0:
                    self.update_status(f"Waiting {play_delay}s...", "orange")
                    if self.stop_event.wait(play_delay): break
                
                self.update_status("Playing...", "green")
                data, fs = sf.read(self.temp_file)
                sd.play(data, fs)
                
                play_duration = len(data) / fs
                start_play = time.time()
                while time.time() - start_play < play_duration:
                    if self.stop_event.is_set():
                        sd.stop()
                        break
                    self.stop_event.wait(0.1)
                    
                if self.stop_event.is_set(): break
                
                self.update_status("Done. Keep file? (5s window)", "blue")
                self.set_widget_state(self.keep_btn, tk.NORMAL)
                
                if self.stop_event.wait(5): 
                    break
                
                self.cleanup()
        finally:
            sd.stop()
            self.cleanup()
            self.set_widget_state(self.record_btn, tk.NORMAL)
            self.set_widget_state(self.stop_btn, tk.DISABLED)
            self.set_widget_state(self.keep_btn, tk.DISABLED)
            self.update_status("Idle", "black")
            self.update_countdown("")

    def keep_audio(self):
        self.keep_flag = True
        self.keep_btn.config(state=tk.DISABLED)
        if os.path.exists(self.temp_file):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = f"kept_audio_{timestamp}.wav"
            os.rename(self.temp_file, new_name)
            self.update_status(f"Saved: {new_name}", "green")

    def cleanup(self):
        if not self.keep_flag and os.path.exists(self.temp_file):
            try:
                os.remove(self.temp_file)
            except OSError:
                pass

if __name__ == "__main__":
    root = tk.Tk()
    app = AudioLooper(root)
    root.mainloop()