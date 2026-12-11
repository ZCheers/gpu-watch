# gpu-watch

一个极简的桌面 NVIDIA GPU / CPU 监控小工具。单窗口、无后台服务、无遥测。

![截图](docs/screenshot.png)

[English](README.md)

## 功能

- **自动识别所有 NVIDIA GPU**：编号、型号、数量、利用率、显存、功耗 / 功耗上限。
- **自动识别 CPU**：型号、逻辑线程数、总体利用率，以及每核心柱状图。
- **跨平台**：Linux、Windows、macOS。GPU 监控需要 NVIDIA 驱动（`nvidia-smi`），
  CPU 部分在所有平台都可用。
- **无后台常驻**：只在窗口打开时每秒采样一次，不写日志、不写缓存。
- **自动滚动**：显卡较多、超出屏幕高度时可滚动查看。
- **优雅降级**：没有 `nvidia-smi` 时只显示提示卡片，CPU 部分照常工作。

## 依赖

| 组件 | 要求 |
|---|---|
| Python | 3.8+ |
| Tkinter | python.org 安装包自带；Linux 需 `python3-tk` |
| psutil | `pip install psutil`（Linux 上缺少时会回退到 `/proc/stat`） |
| NVIDIA GPU | 安装提供 `nvidia-smi` 的 NVIDIA 驱动 |

## 安装与运行

### Linux（桌面启动器）

```bash
git clone https://github.com/Desperadozcx/gpu-watch.git
cd gpu-watch
bash install.sh
```

会在 `~/.local/share/gpu-watch/` 安装程序，并创建应用菜单项和桌面图标。
在应用菜单搜索“GPU”或双击桌面图标即可打开。

### pip（所有平台）

```bash
python3 -m pip install --user .
gpu-watch        # 或：python3 -m gpuwatch
```

Windows 上可用 `py -m pip install --user .`，然后运行 `gpu-watch`。

### macOS

现代 Mac 没有 NVIDIA GPU，窗口只显示 CPU 部分：

```bash
python3 -m pip install --user psutil
python3 -m gpuwatch
```

## 识别原理

- **GPU**：调用 `nvidia-smi --query-gpu=index,name,utilization.gpu,
  memory.used,memory.total,power.draw,power.limit --format=csv,noheader,nounits`，
  支持任意数量的显卡。
- **CPU**：利用率与线程数来自 `psutil`；型号分别取自 `/proc/cpuinfo`（Linux）、
  注册表（Windows）或 `sysctl machdep.cpu.brand_string`（macOS）。
  没有 `psutil` 时，Linux 使用 `/proc/stat` 差分。

### 增加其它 GPU 厂商

`gpuwatch/backends/` 下每个厂商一个模块，后端只需实现：

```python
class MyBackend:
    def available(self) -> bool: ...
    def sample(self):  # -> (list[Gpu], error_message)
        ...
```

然后在 `gpuwatch/backends/__init__.py` 的 `detect_backends()` 中注册即可。

## 开发

```bash
python3 -m unittest discover -s tests -v
```

没有图形显示环境时，界面测试会自动跳过。

## 许可证

MIT，见 [LICENSE](LICENSE)。
