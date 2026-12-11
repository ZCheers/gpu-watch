# gpu-watch

A tiny desktop monitor for NVIDIA GPUs and CPU load. One window, no service,
no telemetry.

![screenshot](docs/screenshot.png)

[中文说明](README.zh-CN.md)

## Features

- **Auto-detects every NVIDIA GPU** — index, model, count, utilisation, VRAM
  and power draw / power limit.
- **Auto-detects the CPU** — model, logical thread count, overall utilisation
  and a per-core bar chart.
- **Cross-platform** — Linux, Windows and macOS. GPU support requires an
  NVIDIA driver (`nvidia-smi`); the CPU section works everywhere.
- **No background daemon** — samples once per second only while the window is
  open, and writes no logs or caches.
- **Scrolls automatically** when a machine has more GPUs than fit on screen.
- **Graceful degradation** — a missing `nvidia-smi` shows an error card but the
  CPU section keeps working.

## Requirements

| Component | Requirement |
|---|---|
| Python | 3.8+ |
| Tkinter | bundled with python.org installers; `python3-tk` on Linux |
| psutil | `pip install psutil` (Linux falls back to `/proc/stat` without it) |
| NVIDIA GPUs | NVIDIA driver providing `nvidia-smi` |

## Install and run

### Linux (desktop launcher)

```bash
git clone https://github.com/Desperadozcx/gpu-watch.git
cd gpu-watch
bash install.sh
```

This creates `~/.local/share/gpu-watch/`, a menu entry and a desktop icon.
Search for "GPU" in the application menu, or double-click the desktop icon.

### pip (all platforms)

```bash
python3 -m pip install --user .
gpu-watch        # or: python3 -m gpuwatch
```

On Windows, `py -m pip install --user .` followed by `gpu-watch` also works.

### macOS

Modern Macs have no NVIDIA GPUs, so the window shows the CPU section only:

```bash
python3 -m pip install --user psutil
python3 -m gpuwatch
```

## How detection works

- **GPUs** — `nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used,
  memory.total,power.draw,power.limit --format=csv,noheader,nounits`. Any
  number of GPUs is supported.
- **CPU** — `psutil` for utilisation and thread count. The model name comes
  from `/proc/cpuinfo` (Linux), the registry (Windows) or
  `sysctl machdep.cpu.brand_string` (macOS). Without `psutil`, Linux uses
  `/proc/stat` deltas.

### Adding another GPU vendor

`gpuwatch/backends/` holds one module per vendor. A backend only needs:

```python
class MyBackend:
    def available(self) -> bool: ...
    def sample(self):  # -> (list[Gpu], error_message)
        ...
```

Append it to `detect_backends()` in `gpuwatch/backends/__init__.py`.

## Development

```bash
python3 -m unittest discover -s tests -v
```

The UI test is skipped automatically when no graphical display is available.

## License

MIT — see [LICENSE](LICENSE).
