#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
sed -n '1p' /etc/os-release
uname -m
grep -m1 "model name" /proc/cpuinfo || true
for f in cpu.max memory.max; do echo "$f $(cat /sys/fs/cgroup/"$f")"; done
for d in /dev/dri /dev/nvidia0; do if test -e "$d"; then echo "$d present"; else echo "$d absent"; fi; done
python3 -c 'import sys, numpy, PIL; print("Python",sys.version.split()[0],"NumPy",numpy.__version__,"Pillow",PIL.__version__)'
for cmd in ffmpeg ffprobe; do "$cmd" -version | sed -n 1p; done
blender --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 --python-expr 'import bpy, numpy,sys; print("Blender", bpy.app.version_string,"Cycles",bpy.app.build_options.cycles,"headless",bpy.app.background,"Python",sys.version.split()[0],"NumPy",numpy.__version__); print("Cycles denoise available",getattr(bpy.app.build_options,"openimagedenoise","unknown"))'
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}' '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' | python3 ../../../tools/cloud/mcp/server.py
