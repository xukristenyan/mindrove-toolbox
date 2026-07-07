"""
Record a session to disk. Output lands in <save_dir>/<save_name>/ as meta.json + data.npz.

    uv run python examples/03_record_session.py                 # real band, 10s
    uv run python examples/03_record_session.py fake 5          # synthetic, 5s
"""

import sys
import time

from mindrove_toolbox import Band

board = sys.argv[1] if len(sys.argv) > 1 else "real"
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0

band = Band({
    "mindrove": {"board": board},
    "recorder": {"save_dir": "./recordings", "flush_seconds": 5.0},  # save_name=None -> timestamp
    "window_seconds": 1.0,
})
band.launch()
band.start_recording()
print(f"recording {seconds:.0f}s ...")
try:
    t0 = time.time()
    while time.time() - t0 < seconds:
        time.sleep(0.05)          # ~20 Hz acquisition loop
        band.get_observations()   # drains + records; also updates the live window
finally:
    band.stop_recording()         # flushes remainder, merges to data.npz
    band.shutdown()

print(f"saved under ./recordings/  (session dir: {band.recorder.session_dir})")
