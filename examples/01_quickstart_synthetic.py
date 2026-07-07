"""
No hardware needed: stream from the SDK's synthetic board to check your install.

    uv run python examples/01_quickstart_synthetic.py
"""

import time

from mindrove_toolbox import Band

# board="fake" is BrainFlow's synthetic signal board — no armband required.
with Band({"mindrove": {"board": "fake", "warmup_seconds": 0.5}, "window_seconds": 1.0}) as band:
    time.sleep(1.0)
    chunk = band.get_observations()
    print(f"sampling_rate : {chunk.sampling_rate} Hz")
    print(f"emg           : {chunk.emg.shape}   (n_channels, n_samples)")
    print(f"imu           : {chunk.imu.shape}   (accel xyz + gyro xyz)")
    print(f"timestamps    : {chunk.timestamps.shape}")
