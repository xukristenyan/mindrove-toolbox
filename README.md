# mindrove-toolbox

A thin Python wrapper around the MindRove SDK for streaming and recording the
8-channel EMG armband. It gives you a clean loop-per-tick API, a crash-safe
recorder, and a synthetic-board mode so you can develop without hardware.

## Install

```bash
uv sync
```

## Quick start (no hardware)

```bash
uv run python examples/01_quickstart_synthetic.py
```

This streams from BrainFlow's synthetic board (`board="fake"`) — a good way to
confirm the install before plugging in the band.

## Concepts

Two layers, mirroring a driver + facade split:

- **`MindRoveBand`** (`mindrove.py`) — the low-level driver. Owns the SDK
  session and exposes two reads: a non-destructive **peek** (latest N samples)
  and a destructive **drain** (everything since last call, removed from the
  buffer).
- **`Band`** (`band.py`) — the high-level facade you normally use. Wraps a
  `MindRoveBand` plus an optional `Recorder`, and picks the read strategy for
  you: **configure a recorder → it drains every tick (every sample captured
  once) and still serves you the latest window; no recorder → it peeks.** Either
  way `get_observations()` returns the same thing: an `EMGChunk` of the most
  recent `window_seconds` of samples.

An `EMGChunk` has `.emg` `(n_channels, n_samples)`, `.imu` `(6, n_samples)` or
`None`, `.timestamps` `(n_samples,)`, and `.sampling_rate`.

## Online streaming

Use the latest window each tick — for a model, a visualizer, etc.:

```python
from mindrove_toolbox import Band

band = Band({"mindrove": {"board": "real"}, "window_seconds": 1.0})  # 1 second of samples
band.launch()
try:
    while band.is_alive:
        window = band.get_observations()   # EMGChunk: the latest window_seconds of samples
        ...                                # your inference / display
finally:
    band.shutdown()
```

See `examples/02_stream_online.py`.

## Recording

Add a `recorder` to capture a complete, gap-free stream to disk while still
getting a live window:

```python
from mindrove_toolbox import Band

band = Band({
    "mindrove": {"board": "real"},
    "recorder": {"save_dir": "./recordings", "flush_seconds": 5.0},
    "window_seconds": 1.0,
})
band.launch()
band.start_recording()
# ... call band.get_observations() in a loop ...
band.stop_recording()
band.shutdown()
```

See `examples/03_record_session.py`. Each session is written to
`<save_dir>/<save_name>/`:

```
meta.json          board, sampling_rate, channel layout, start time
data.npz           emg (n_ch, N), timestamps (N,), imu (6, N) when include_imu
```

During recording, data is flushed to `chunk_*.npz` every `flush_seconds`
(crash-safe) and merged into a single compressed `data.npz` at stop. Read a
session back with `examples/04_read_recording.py`.

### A note on timestamps

The WiFi band delivers samples in packets and stamps them with host-arrival
time, so the saved `timestamps` are **packet-quantized, not accurate per-sample
times** — but no samples are dropped (the count matches duration × rate). For
fine-grained timing use `sample_index / sampling_rate` (the board's clock is
fixed). Use the host timestamps only for coarse cross-modal alignment (e.g. to
video) and dropout detection.

## Config reference

```python
BandConfig(
    mindrove = MindRoveConfig(
        board          = "real",     # "real" (WiFi armband) | "fake" (synthetic)
        buffer_size    = 450000,    # SDK ring-buffer size, samples
        include_imu    = True,       # capture accel + gyro alongside EMG
        warmup_seconds = 1.0,        # settle time discarded at launch
    ),
    recorder = RecorderConfig(       # or None for pure online (peek)
        save_dir      = "./recordings",
        save_name     = None,        # None -> timestamp at start()
        flush_seconds = 5.0,
    ),
    window_seconds = 1.0,            # latest-window length, in seconds
)
```

Configs accept plain dicts too (as shown in the examples); they're normalized to
dataclasses on construction.

## Connecting the real band

The armband is its own WiFi access point. Plug in the supplied USB WiFi dongle
and join the band's `mindrove*` network; it hands your machine an address on
`192.168.4.0/24` with the band at `192.168.4.1`. Once connected,
`board="real"` works with no extra configuration. (You can stay on ethernet for
everything else — the band's route won't take over your default.)

## Examples

| Script | What it shows |
|---|---|
| `examples/01_quickstart_synthetic.py` | Stream from the synthetic board (no hardware) |
| `examples/02_stream_online.py` | Online loop, latest-window peek mode |
| `examples/03_record_session.py` | Record a gap-free session to disk |
| `examples/04_read_recording.py` | Load a saved session back and inspect it |
