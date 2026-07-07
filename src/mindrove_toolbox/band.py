"""
Band: high-level facade over MindRoveBand + optional Recorder.
"""

from __future__ import annotations
import time
import numpy as np

from .chunk import EMGChunk
from .config import BandConfig
from .mindrove import MindRoveBand
from .recorder import Recorder


class Band:
    def __init__(self, config=None):
        if isinstance(config, dict):
            config = BandConfig(**config)
        self.cfg = config or BandConfig()
        self.mindrove = MindRoveBand(self.cfg.mindrove)
        self.recorder = Recorder(self.cfg.recorder) if self.cfg.recorder is not None else None
        self._drain = self.recorder is not None
        self.window_size = None
        self._win_emg = None
        self._win_imu = None
        self._win_ts = None
        self._is_alive = False

    def launch(self):
        self.mindrove.launch()
        self.window_size = round(self.cfg.window_seconds * self.mindrove.sampling_rate)
        if self._drain:
            self._win_emg = np.empty((len(self.mindrove.emg_rows), 0))
            self._win_ts = np.empty((0,))
            self._win_imu = np.empty((6, 0)) if self.cfg.mindrove.include_imu else None
        self._is_alive = True

    def get_observations(self):
        if not self._drain:
            return self.mindrove.read(n=self.window_size, latest=True)
        chunk = self.mindrove.read(latest=False)
        self.recorder.update(chunk)
        self._extend_window(chunk)
        return EMGChunk(
            emg=self._win_emg,
            imu=self._win_imu,
            timestamps=self._win_ts,
            sampling_rate=self.mindrove.sampling_rate,
        )

    def _extend_window(self, chunk):
        w = self.window_size
        self._win_emg = np.concatenate([self._win_emg, chunk.emg], axis=1)[:, -w:]
        self._win_ts = np.concatenate([self._win_ts, chunk.timestamps])[-w:]
        if self._win_imu is not None and chunk.imu is not None:
            self._win_imu = np.concatenate([self._win_imu, chunk.imu], axis=1)[:, -w:]

    def start_recording(self):
        if self.recorder is None:
            return
        self.recorder.start(metadata={
            "board": self.cfg.mindrove.board,
            "sampling_rate": self.mindrove.sampling_rate,
            "emg_channels": self.mindrove.emg_rows,
            "accel_channels": self.mindrove.accel_rows,
            "gyro_channels": self.mindrove.gyro_rows,
            "include_imu": self.cfg.mindrove.include_imu,
            "start_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        })

    def stop_recording(self):
        if self.recorder is not None:
            self.recorder.stop()

    def shutdown(self):
        self.stop_recording()
        self.mindrove.shutdown()
        self._is_alive = False

    @property
    def is_alive(self):
        return self._is_alive

    def __enter__(self):
        self.launch()
        return self

    def __exit__(self, *exc):
        self.shutdown()
