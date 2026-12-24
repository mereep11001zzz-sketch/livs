#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
test -d "$1/.git"
binary=$(command -v codex)
timeout 45 bwrap --unshare-all --new-session --die-with-parent --clearenv \
  --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
  --ro-bind "$binary" /runtime/codex --tmpfs /tmp --proc /proc --dev /dev \
  --ro-bind "$1" /case --chdir /case --setenv HOME /tmp/home \
  --setenv CODEX_HOME /tmp/codex --setenv PATH /runtime:/usr/bin:/bin \
  --setenv LANG C.UTF-8 --setenv RUST_LOG error \
  /usr/bin/python3 -I -B - "$2" "$3" < "$here/discovery.py"
