import os
import unittest


def _has_display():
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


@unittest.skipUnless(_has_display(), "no graphical display")
class DrawTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        self.root = tk.Tk()
        self.root.withdraw()
        self.canvas = tk.Canvas(self.root)

    def tearDown(self):
        self.root.destroy()

    def _labels(self):
        return [self.canvas.itemcget(item, "text")
                for item in self.canvas.find_all() if self.canvas.type(item) == "text"]

    def test_gpu_and_cpu(self):
        from gpuwatch.app import draw
        from gpuwatch.backends.nvidia import Gpu
        gpus = [Gpu(0, "NVIDIA A100", 87, 10240, 40960, 310.2, 400),
                Gpu(1, "NVIDIA RTX A6000", 0, 0, 49152, 68.5, 300)]
        height = draw(self.canvas, gpus, "", (50.0, [0.0]*32), "Test CPU")
        self.root.update_idletasks()
        labels = self._labels()
        for expected in ["GPU 0", "GPU 1", "GPU 利用率", "显存占用", "功耗",
                         "87%", "25%", "10240 / 40960 MiB", "78%", "310 / 400 W",
                         "23%", "68 / 300 W", "CPU", "CPU 利用率", "各核心",
                         "50%", "32 线程", "Test CPU"]:
            self.assertIn(expected, labels)
        self.assertGreaterEqual(height, 500)

    def test_no_gpu_keeps_cpu(self):
        from gpuwatch.app import draw
        height = draw(self.canvas, [], "未找到 nvidia-smi：请安装 NVIDIA 驱动",
                      (None, []), "Test CPU")
        self.root.update_idletasks()
        labels = self._labels()
        self.assertIn("未找到 nvidia-smi：请安装 NVIDIA 驱动", labels)
        self.assertIn("CPU", labels)
        self.assertIn("各核心", labels)
        self.assertLess(height, 400)


if __name__ == "__main__":
    unittest.main()
