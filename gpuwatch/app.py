"""Tkinter user interface for gpu-watch."""

import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from . import cpu
from .backends import detect_backends

BG, FG, MUTED = "#10171c", "#f1f6f8", "#a4b6c0"
CARD, TRACK = "#1b262e", "#354650"
MINT, GOLD, BLUE = "#50dec1", "#ffc16c", "#7fb2ff"
CPU_C = "#c39bff"
WIDTH = 500
GPU_H, GPU_GAP = 164, 10
CPU_H = 160
HEADER_H = 60


def _label(c, x, y, text, size=14, color=FG, right=False, mono=False):
    family = "DejaVu Sans Mono" if mono else "Noto Sans CJK SC"
    c.create_text(x, y, text=text, fill=color, anchor="e" if right else "w",
                  font=(family, -size, "bold" if size >= 17 else "normal"))


def _box(c, x, y, w, h, color):
    c.create_rectangle(x, y, x+w, y+h, fill=color, outline="")


def _gpu_card(c, y, gpu):
    _box(c, 12, y, 476, GPU_H, CARD)
    _label(c, 28, y+24, "GPU %d" % gpu.index, 18, mono=True)
    _label(c, 472, y+24, gpu.name[:39], 14, MUTED, True, True)
    specs = [(58, "GPU 利用率", gpu.util,
              "N/A" if gpu.util is None else "%d%%" % gpu.util, None, MINT),
             (96, "显存占用", gpu.mem_used*100/gpu.mem_total,
              "%d%%" % round(gpu.mem_used*100/gpu.mem_total),
              "%d / %d MiB" % (gpu.mem_used, gpu.mem_total), GOLD)]
    if gpu.power is None:
        specs.append((134, "功耗", None, "N/A", None, BLUE))
    elif gpu.power_limit:
        pct = gpu.power*100/gpu.power_limit
        specs.append((134, "功耗", pct, "%d%%" % round(pct),
                      "%d / %d W" % (round(gpu.power), round(gpu.power_limit)), BLUE))
    else:
        specs.append((134, "功耗", None, "%d W" % round(gpu.power),
                      "%d W" % round(gpu.power), BLUE))
    for offset, title, percent, value, detail, color in specs:
        line = y + offset
        _label(c, 28, line, title)
        if detail is not None:
            _label(c, 376, line, detail, 14, MUTED, True, True)
        _label(c, 472, line, value, 21, color, True, True)
        _box(c, 28, line+17, 444, 7, TRACK)
        if percent:
            _box(c, 28, line+17, 444*min(percent, 100)/100, 7, color)


def _cpu_card(c, y, sample, model):
    overall, cores = sample if sample else (None, [])
    _box(c, 12, y, 476, CPU_H, CARD)
    _label(c, 28, y+24, "CPU", 18, mono=True)
    _label(c, 472, y+24, model[:39], 14, MUTED, True, True)
    _label(c, 28, y+58, "CPU 利用率")
    if cores:
        _label(c, 376, y+58, "%d 线程" % len(cores), 14, MUTED, True, True)
    _label(c, 472, y+58, "N/A" if overall is None else "%.0f%%" % overall,
           21, CPU_C, True, True)
    _box(c, 28, y+75, 444, 7, TRACK)
    if overall:
        _box(c, 28, y+75, 444*min(overall, 100)/100, 7, CPU_C)
    _label(c, 28, y+96, "各核心")
    if cores:
        count = len(cores)
        if count <= 32:
            groups = cores
        else:
            groups = []
            for i in range(32):
                chunk = cores[i*count//32:(i+1)*count//32]
                groups.append(sum(chunk)/max(1, len(chunk)))
        gap = 3
        bar_width = (444 - gap*(len(groups)-1)) / len(groups)
        top, height = y+108, 38
        for j, value in enumerate(groups):
            x = 28 + j*(bar_width+gap)
            _box(c, x, top, bar_width, height, "#2a3940")
            fill = height * min(max(value, 0), 100) / 100
            if fill > 0:
                _box(c, x, top+height-fill, bar_width, fill, CPU_C)


def draw(c, gpus, error, cpu_sample=(None, []), model="CPU"):
    """Draw one frame and return the required canvas height."""
    c.delete("all")
    _label(c, 22, 30, "GPU / CPU 监控", 20)
    if gpus:
        status, color, mono = time.strftime("%H:%M:%S"), MINT, True
    elif error:
        status, color, mono = "GPU 不可用", GOLD, False
    else:
        status, color, mono = "正在读取", MINT, False
    _label(c, 478, 30, status, 14, color, True, mono)
    y = HEADER_H
    if error:
        _box(c, 12, y, 476, 64, CARD)
        _label(c, 28, y+32, error, 14, GOLD)
        y += 74
    else:
        for gpu in gpus:
            _gpu_card(c, y, gpu)
            y += GPU_H + GPU_GAP
    _cpu_card(c, y, cpu_sample, model)
    return y + CPU_H + 12


def _apply_scaling(root):
    # Some X servers report a bogus physical screen size (e.g. 51537 mm),
    # which gives Tk a scaling near zero and hides all pixel-sized text.
    dpi = root.winfo_fpixels("1i")
    root.tk.call("tk", "scaling", (dpi if 48 <= dpi <= 600 else 96.0) / 72.0)


class MonitorApp:
    def __init__(self, root, backends):
        self.root = root
        self.backends = backends
        self.model = cpu.model_name()
        self.sampler = cpu.CpuSampler()
        self.results = queue.Queue()
        self.state = None
        self.size = (WIDTH, 578)
        self.scrollable = False

        root.title("GPU / CPU 监控")
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=WIDTH, height=578, bg=BG,
                                highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(root, orient="vertical", command=self.canvas.yview)
        self.canvas.grid(row=0, column=0)
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.scrollbar.grid_remove()
        self.canvas.configure(yscrollcommand=lambda first, last: self.scrollbar.set(first, last))
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)
        self.canvas.bind_all("<Button-4>", self._on_wheel)
        self.canvas.bind_all("<Button-5>", self._on_wheel)
        draw(self.canvas, [], "", (None, []), self.model)

        threading.Thread(target=self._poll, daemon=True).start()
        self._refresh()

    def _poll(self):
        while True:
            start = time.monotonic()
            gpus, errors = [], []
            for backend in self.backends:
                found, error = backend.sample()
                gpus.extend(found)
                if error:
                    errors.append(error)
            if not self.backends:
                errors.append("未检测到 NVIDIA GPU（未安装 nvidia-smi）")
            error = "" if gpus else "；".join(errors)
            self.results.put((gpus, error, self.sampler.sample()))
            time.sleep(max(0.2, 1 - (time.monotonic() - start)))

    def _refresh(self):
        try:
            self.state = self.results.get_nowait()
        except queue.Empty:
            pass
        if self.state is not None:
            gpus, error, sample = self.state
            self._fit(draw(self.canvas, gpus, error, sample, self.model))
        self.root.after(100, self._refresh)

    def _fit(self, content):
        max_height = max(320, self.root.winfo_screenheight() - 160)
        if content > max_height:
            self.scrollable = True
            height = max_height
            self.scrollbar.grid()
            width = WIDTH + self.scrollbar.winfo_reqwidth()
        else:
            self.scrollable = False
            height = content
            self.scrollbar.grid_remove()
            self.canvas.yview_moveto(0)
            width = WIDTH
        self.canvas.configure(height=height, scrollregion=(0, 0, WIDTH, content))
        if (width, height) != self.size:
            self.size = (width, height)
            self.root.geometry("%dx%d" % (width, height))

    def _on_wheel(self, event):
        if not self.scrollable:
            return
        if getattr(event, "num", None) == 4:
            self.canvas.yview_scroll(-1, "units")
        elif getattr(event, "num", None) == 5:
            self.canvas.yview_scroll(1, "units")
        elif getattr(event, "delta", 0):
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")


def main():
    root = tk.Tk()
    _apply_scaling(root)
    MonitorApp(root, detect_backends())
    root.mainloop()
