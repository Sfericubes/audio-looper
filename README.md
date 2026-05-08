# audio-looper

A Python/Tkinter audio looping tool.

## Features

* **Dual Modes:** Record using fixed-duration (seconds) or tempo-synced intervals (BPM and Time Signature).
* **Precision Timing:** Configurable pre-recording delays and immediate automated playback.
* **Export:** Persistent WAV file storage for captured audio loops.

### System Requirements

Linux environments require PortAudio development headers to interface with system audio hardware.

```bash
sudo apt install portaudio19-dev
```

### Installation

Initialize a virtual environment and install project dependencies.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Execution

```bash
python3 audio_looper.py
```
