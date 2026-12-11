#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"

PY=${PYTHON:-/usr/bin/python3}
if ! "$PY" -c 'import tkinter' 2>/dev/null; then
    echo '缺少 tkinter，请先安装：sudo apt install python3-tk' >&2
    exit 1
fi
if ! "$PY" -c 'import psutil' 2>/dev/null; then
    echo '提示：未安装 psutil，CPU 数据将使用 /proc 回退。'
fi

dest="$HOME/.local/share/gpu-watch"
apps="$HOME/.local/share/applications"
mkdir -p "$dest" "$apps"
rm -rf "$dest/gpuwatch"
cp -r gpuwatch "$dest/"
rm -f "$dest"/monitor.py "$dest"/monitor.py.bak-*

cat > "$dest/run.sh" <<EOF
#!/bin/sh
cd "\$(dirname "\$0")" && exec "$PY" -m gpuwatch "\$@"
EOF
chmod 755 "$dest/run.sh"

entry="$apps/gpu-watch.desktop"
cat > "$entry" <<EOF
[Desktop Entry]
Type=Application
Name=GPU / CPU 监控
Exec="$dest/run.sh"
Icon=utilities-system-monitor
Terminal=false
Categories=System;Monitor;
EOF
chmod 644 "$entry"

desktop=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
if [ -n "$desktop" ] && [ "$desktop" != "$HOME" ]; then
    mkdir -p "$desktop"
    install -m 755 "$entry" "$desktop/gpu-watch.desktop"
    gio set "$desktop/gpu-watch.desktop" metadata::trusted true 2>/dev/null \
        || echo '请右键桌面图标，选择“允许启动”'
fi

command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$apps" >/dev/null 2>&1 || true
echo '安装完成，可在应用菜单搜索 "GPU" 打开'
