"""
Configuration for a MindRove band.
"""
from __future__ import annotations
from dataclasses import dataclass, field

# Maps our friendly board names to the SDK's BoardIds member names.
# "real" -> MINDROVE_WIFI_BOARD (0): the 8-channel EMG armband (connects over WiFi)
# "fake" -> SYNTHETIC_BOARD (-1): BrainFlow's fake-signal board, for testing with no hardware
BOARD_ALIASES = {
    "real": "MINDROVE_WIFI_BOARD",
    "fake": "SYNTHETIC_BOARD",
}
VALID_BOARDS = frozenset(BOARD_ALIASES)


@dataclass
class MindRoveConfig:
    board: str = "real"
    buffer_size: int = 450_000  # SDK stream buffer, samples
    include_imu: bool = True
    warmup_seconds: float = 1.0

    def __post_init__(self):
        if self.board not in VALID_BOARDS:
            raise ValueError(f"board must be one of {sorted(VALID_BOARDS)}, got {self.board!r}.")
        if self.buffer_size <= 0:
            raise ValueError(f"buffer_size must be positive, got {self.buffer_size}.")
        if self.warmup_seconds < 0:
            raise ValueError(f"warmup_seconds must be non-negative, got {self.warmup_seconds}.")


@dataclass
class RecorderConfig:
    save_dir: str = "./recordings"
    save_name: str | None = None  # None = timestamp at start()
    flush_seconds: float = 5.0  # cadence for flushing buffered chunks to disk

    def __post_init__(self):
        if self.flush_seconds < 0:
            raise ValueError(f"flush_seconds must be non-negative, got {self.flush_seconds}.")


@dataclass
class BandConfig:
    mindrove: MindRoveConfig | dict = field(default_factory=MindRoveConfig)
    recorder: RecorderConfig | dict | None = None  # None = pure online
    window_seconds: float = 1.0  # online latest-window length, in seconds

    def __post_init__(self):
        if isinstance(self.mindrove, dict):
            self.mindrove = MindRoveConfig(**self.mindrove)
        if isinstance(self.recorder, dict):
            self.recorder = RecorderConfig(**self.recorder)
        if self.window_seconds <= 0:
            raise ValueError(f"window_seconds must be positive, got {self.window_seconds}.")
