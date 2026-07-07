"""
Load a recorded session back and inspect it.

Note on time: the MindRove WiFi band delivers samples in packets, so the saved
host `timestamps` are packet-quantized, not accurate per-sample times. The board
samples at a fixed rate, so the correct fine time base is sample_index / rate.
Use the host timestamps only for coarse cross-modal alignment / dropout checks.

    uv run python examples/04_read_recording.py ./recordings/<session_dir>
"""

import json
import sys
from pathlib import Path

import numpy as np

session = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted(Path("./recordings").iterdir())[-1]

meta = json.loads((session / "meta.json").read_text())
data = np.load(session / "data.npz")
emg, ts = data["emg"], data["timestamps"]
rate = meta["sampling_rate"]

print(f"session   : {session}")
print(f"board     : {meta['board']}   sampling_rate: {rate} Hz")
print(f"emg       : {emg.shape}   ({emg.shape[1] / rate:.2f}s of samples)")
if "imu" in data.files:
    print(f"imu       : {data['imu'].shape}")

# fine time base — uniform, from the board's fixed rate (not the jittery host clock)
t = np.arange(emg.shape[1]) / rate
print(f"duration  : {t[-1]:.2f}s (reconstructed from sample index / rate)")
print(f"host-clock span: {ts[-1] - ts[0]:.2f}s   (for coarse alignment only)")
