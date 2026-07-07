"""
EMGChunk: the payload read() returns.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass
class EMGChunk:
    emg: np.ndarray                # (n_emg, n_samples)
    imu: np.ndarray | None         # (6, n_samples): accel xyz + gyro xyz
    timestamps: np.ndarray | None  # (n_samples,)
    sampling_rate: float
