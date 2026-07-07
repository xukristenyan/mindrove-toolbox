"""
Recorder: incremental crash-safe EMG capture.

Buffers drained chunks and flushes numbered .npz files every flush_seconds,
then merges them into one compressed data.npz at stop().
"""

from __future__ import annotations
import json
import time
from pathlib import Path
import numpy as np

from .config import RecorderConfig


class Recorder:
    def __init__(self, config=None):
        if isinstance(config, dict):
            config = RecorderConfig(**config)
        self.cfg = config or RecorderConfig()
        self._recording = False
        self._i = 0
        self._buf = []
        self._last_flush = 0.0
        self.session_dir = None

    def start(self, metadata=None):
        if self._recording:
            return
        name = self.cfg.save_name or time.strftime("%Y%m%d_%H%M%S")
        self.session_dir = Path(self.cfg.save_dir) / name
        self.session_dir.mkdir(parents=True, exist_ok=True)
        with open(self.session_dir / "meta.json", "w") as f:
            json.dump(metadata or {}, f, indent=2)
        self._i = 0
        self._buf = []
        self._last_flush = time.time()
        self._recording = True

    def update(self, chunk):
        if not self._recording:
            return
        if chunk.emg.shape[1] == 0:
            return
        self._buf.append(chunk)
        if time.time() - self._last_flush >= self.cfg.flush_seconds:
            self._flush()

    def stop(self):
        if not self._recording:
            return
        self._flush()
        self._recording = False
        self._merge()

    def _flush(self):
        if not self._buf:
            return
        arrays = {
            "emg": np.concatenate([c.emg for c in self._buf], axis=1),
            "timestamps": np.concatenate([c.timestamps for c in self._buf]),
        }
        if self._buf[0].imu is not None:
            arrays["imu"] = np.concatenate([c.imu for c in self._buf], axis=1)
        np.savez(self.session_dir / f"chunk_{self._i:06d}.npz", **arrays)
        self._i += 1
        self._buf = []
        self._last_flush = time.time()

    def _merge(self):
        files = sorted(self.session_dir.glob("chunk_*.npz"))
        if not files:
            return
        loaded = [np.load(f) for f in files]
        arrays = {
            "emg": np.concatenate([d["emg"] for d in loaded], axis=1),
            "timestamps": np.concatenate([d["timestamps"] for d in loaded]),
        }
        if all("imu" in d.files for d in loaded):
            arrays["imu"] = np.concatenate([d["imu"] for d in loaded], axis=1)
        np.savez_compressed(self.session_dir / "data.npz", **arrays)
        for f in files:
            f.unlink()
