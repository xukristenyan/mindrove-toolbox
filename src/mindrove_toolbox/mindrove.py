"""
The MindRove band: launch, read, shutdown.
"""

from __future__ import annotations
import time
from mindrove.board_shim import BoardIds, BoardShim, MindRoveInputParams

from .chunk import EMGChunk
from .config import BOARD_ALIASES, MindRoveConfig


class MindRoveBand:
    def __init__(self, config=None):
        if isinstance(config, dict):
            config = MindRoveConfig(**config)
        self.cfg = config or MindRoveConfig()
        self._board = None
        self.sampling_rate = None
        self.emg_rows = None
        self.accel_rows = None
        self.gyro_rows = None
        self.timestamp_row = None
        self.battery_row = None

    def launch(self):
        # create a default MindroveInputParams parameter and initialize the main board
        board_id = getattr(BoardIds, BOARD_ALIASES[self.cfg.board])
        self._board = BoardShim(board_id, MindRoveInputParams())

        try:
            # prepare for connection
            self._board.prepare_session()
            self._board.start_stream(self.cfg.buffer_size)
            print(f"[MindRove:{self.cfg.board}] stream started")

            self.sampling_rate = BoardShim.get_sampling_rate(board_id)
            self.emg_rows = BoardShim.get_emg_channels(board_id)
            if self.cfg.include_imu:
                self.accel_rows = BoardShim.get_accel_channels(board_id)
                self.gyro_rows = BoardShim.get_gyro_channels(board_id)
            self.timestamp_row = BoardShim.get_timestamp_channel(board_id)
            self.battery_row = self._battery_channel(board_id)

            warmup = self._warmup()
            self._report_battery(warmup)

        except Exception:
            self.shutdown()
            raise

    def _warmup(self):
        if self.cfg.warmup_seconds > 0:
            time.sleep(self.cfg.warmup_seconds)
            return self._board.get_board_data()
        return None

    def _battery_channel(self, board_id):
        try:
            return BoardShim.get_battery_channel(board_id)
        except Exception:
            return None

    def _report_battery(self, data):
        if data is None or data.shape[1] == 0:
            data = self._board.get_current_board_data(1)
        if self.battery_row is None or data.shape[1] == 0:
            print(f"[MindRove:{self.cfg.board}] battery: unavailable")
            return
        print(f"[MindRove:{self.cfg.board}] battery: {data[self.battery_row, -1]:.0f}%")

    def read_raw(self, n=None, latest=True):
        if not latest:
            return self._board.get_board_data(n)
        if n is None:
            n = self._board.get_board_data_count()
        return self._board.get_current_board_data(n)

    def read(self, n=None, latest=True):
        raw = self.read_raw(n, latest)
        imu = raw[self.accel_rows + self.gyro_rows] if self.cfg.include_imu else None
        return EMGChunk(
            emg=raw[self.emg_rows],
            imu=imu,
            timestamps=raw[self.timestamp_row],
            sampling_rate=self.sampling_rate,
        )

    def shutdown(self):
        if self._board is not None and self._board.is_prepared():
            self._board.release_session()
        self._board = None

    def __enter__(self):
        self.launch()
        return self

    def __exit__(self, *exc):
        self.shutdown()
