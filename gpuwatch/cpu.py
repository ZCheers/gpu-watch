"""CPU model, thread count and utilisation.

``psutil`` is used when it is installed; on Linux the sampler falls back to
``/proc/stat`` so the tool still works without third-party packages.
"""

import os
import platform
import subprocess

try:
    import psutil
except ImportError:  # pragma: no cover - depends on the environment
    psutil = None


def model_name() -> str:
    system = platform.system()
    if system == "Linux":
        try:
            with open("/proc/cpuinfo") as handle:
                for line in handle:
                    key, sep, value = line.partition(":")
                    if sep and key.strip() in ("model name", "Model", "Processor"):
                        value = value.strip()
                        if value:
                            return value
        except OSError:
            pass
    elif system == "Darwin":
        try:
            return subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"],
                text=True, timeout=2).strip()
        except (OSError, subprocess.SubprocessError):
            pass
    elif system == "Windows":
        try:
            import winreg

            path = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
                return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        except OSError:
            pass
    return platform.processor() or "CPU"


def core_count() -> int:
    if psutil is not None:
        count = psutil.cpu_count(logical=True)
    else:
        count = os.cpu_count()
    return count or 1


def parse_proc_stat(text: str):
    """Turn /proc/stat text into ``[(total, idle), ...]`` (aggregate first)."""
    stats = []
    for line in text.splitlines():
        if not line.startswith("cpu"):
            continue
        values = [int(value) for value in line.split()[1:9]]
        if len(values) < 4 or any(value < 0 for value in values):
            raise ValueError
        idle = values[3] + (values[4] if len(values) > 4 else 0)
        stats.append((sum(values), idle))
    if not stats:
        raise ValueError
    return stats


def proc_usage(prev, cur):
    """Return ``(overall_percent, [per_core_percent, ...])`` for two snapshots."""
    if not prev or not cur or len(prev) != len(cur):
        return None, []
    overall, cores = None, []
    for index, ((prev_total, prev_idle), (total, idle)) in enumerate(zip(prev, cur)):
        delta_total, delta_idle = total - prev_total, idle - prev_idle
        if delta_total <= 0:
            return None, []
        percent = min(100.0, max(0.0, (delta_total - delta_idle) * 100.0 / delta_total))
        if index == 0:
            overall = percent
        else:
            cores.append(percent)
    return overall, cores


class CpuSampler:
    def __init__(self):
        self._prev = None
        if psutil is not None:
            # Prime psutil's internal counters so the first reading is useful.
            psutil.cpu_percent(interval=None)
            psutil.cpu_percent(interval=None, percpu=True)

    def sample(self):
        if psutil is not None:
            try:
                return (psutil.cpu_percent(interval=None),
                        psutil.cpu_percent(interval=None, percpu=True))
            except Exception:  # pragma: no cover - platform corner cases
                pass
        if platform.system() != "Linux":
            return None, []
        try:
            with open("/proc/stat") as handle:
                cur = parse_proc_stat(handle.read())
        except (OSError, ValueError):
            return None, []
        prev, self._prev = self._prev, cur
        if prev is None:
            return None, []
        return proc_usage(prev, cur)
