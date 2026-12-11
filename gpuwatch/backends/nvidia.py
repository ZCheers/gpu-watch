"""NVIDIA backend based on the ``nvidia-smi`` command line tool."""

import csv
import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import List, Optional

QUERY = [
    "--query-gpu=index,name,utilization.gpu,memory.used,memory.total,power.draw,power.limit",
    "--format=csv,noheader,nounits",
]


@dataclass(frozen=True)
class Gpu:
    index: int
    name: str
    util: Optional[int]
    mem_used: int
    mem_total: int
    power: Optional[float]
    power_limit: Optional[float]


def _find_exe():
    exe = shutil.which("nvidia-smi")
    if exe:
        return exe
    if os.name == "nt":
        legacy = r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"
        if os.path.isfile(legacy):
            return legacy
    return None


def _number(text):
    if text.strip(" []") in ("N/A", "Not Supported"):
        return None
    value = float(text)
    if value != value:  # NaN
        raise ValueError
    return value


def parse(data: str) -> List[Gpu]:
    gpus = []
    for values in csv.reader(data.strip().splitlines(), skipinitialspace=True):
        if len(values) != 7:
            raise ValueError
        index, name, util, used, total, power, limit = values
        util = _number(util)
        power, limit = _number(power), _number(limit)
        used, total = int(used), int(total)
        if util is not None:
            util = int(util)
        if (not 0 <= used <= total or total == 0 or
                (util is not None and not 0 <= util <= 100) or
                (power is not None and power < 0) or
                (limit is not None and limit <= 0)):
            raise ValueError
        gpus.append(Gpu(int(index), name, util, used, total, power, limit))
    if not gpus:
        raise ValueError
    return sorted(gpus, key=lambda gpu: gpu.index)


class NvidiaBackend:
    name = "NVIDIA"

    def __init__(self, exe: Optional[str] = None):
        self.exe = _find_exe() if exe is None else exe

    def available(self) -> bool:
        return bool(self.exe)

    def sample(self):
        if not self.exe:
            return [], "未找到 nvidia-smi：请安装 NVIDIA 驱动"
        try:
            output = subprocess.check_output(
                [self.exe] + QUERY, timeout=5, text=True, stderr=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except FileNotFoundError:
            return [], "未找到 nvidia-smi：请安装 NVIDIA 驱动"
        except subprocess.TimeoutExpired:
            return [], "读取 NVIDIA GPU 超时"
        except (OSError, subprocess.CalledProcessError):
            return [], "无法执行 nvidia-smi，请检查 NVIDIA 驱动"
        try:
            return parse(output), ""
        except (ValueError, csv.Error):
            return [], "无法解析 nvidia-smi 输出"
