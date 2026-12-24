#!/usr/bin/env bash
set -euo pipefail
# Use only the task snapshot, system executables, and one non-interactive Codex binary.
# No parent source, host home, model credentials or network devices are mounted.
here=$(cd "$(dirname "$0")" && pwd)
test -d "$1/.git"
test ! -e "$1/.git/objects/info/alternates"
binary=$(command -v codex)
timeout 55 bwrap --unshare-all --new-session --die-with-parent --clearenv \
  --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
  --ro-bind "$binary" /runtime/codex --tmpfs /tmp --proc /proc --dev /dev \
  --ro-bind "$1" /case --chdir /case --setenv HOME /tmp/home \
  --setenv CODEX_HOME /tmp/codex --setenv PATH /runtime:/usr/bin:/bin \
  --setenv LANG C.UTF-8 --setenv RUST_LOG error \
  /usr/bin/python3 -I -B - < "$here/catalog_probe.py"
