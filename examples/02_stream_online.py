"""
Online streaming (no recorder): each tick returns the latest window for real-time use.

    uv run python examples/02_stream_online.py          # real band
    uv run python examples/02_stream_online.py fake      # synthetic board
"""

import sys
import time

from mindrove_toolbox import Band

board = sys.argv[1] if len(sys.argv) > 1 else "real"

band = Band({"mindrove": {"board": board}, "window_seconds": 1.0})  # 1 second of samples
band.launch()
try:
    for _ in range(20):
        time.sleep(0.1)
        window = band.get_observations()      # latest window_seconds of samples, an EMGChunk
        rms = (window.emg ** 2).mean() ** 0.5
        print(f"window {window.emg.shape}   overall RMS {rms:8.1f}")
finally:
    band.shutdown()
