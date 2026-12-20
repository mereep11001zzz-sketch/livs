#!/usr/bin/env python3
"""Build evidence for the native-only (no physical GPU or GUI) tooling gate."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import sys


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return {"sha256": h.hexdigest(), "bytes": path.stat().st_size}


def git(root, *args):
    try:
        p = subprocess.run(["git", "-C", str(root), *args], check=True,
                           capture_output=True, text=True, timeout=8)
        return p.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def first_line(path):
    if path.is_file():
        return next(iter(path.read_text(encoding="utf-8", errors="replace").splitlines()), None)
    return None


def verify(out):
    """Verify evidence bytes, not the authenticity of their source."""
    root = out.resolve(strict=True)
    data = json.loads((root / "native-evidence.json").read_text(encoding="utf-8"))
    if data.get("schema") != "livs-native-evidence-v1":
        raise ValueError("Unknown evidence schema")
    artifacts = data.get("artifacts")
    if not isinstance(artifacts, dict) or not artifacts:
        raise ValueError("Evidence has no artifacts")
    for name, expected in artifacts.items():
        path = (root / name).resolve(strict=True)
        if root not in path.parents or not path.is_file() or sha(path) != expected:
            raise ValueError(f"Artifact verification failed: {name}")
    if data.get("status") != "pass":
        raise ValueError("Evidence files match, but native build did not pass")
    must_pass = ("compile", "runtime-self-test", "render", "disk-save", "benchmark")
    if any(data.get("checks", {}).get(name, {}).get("exit_code") != 0 for name in must_pass):
        raise ValueError("Evidence lacks required successful stages")
    if not {"native-preview.ppm", "world.save"} <= artifacts.keys():
        raise ValueError("Evidence lacks required output files")
    print(f"Verified {len(artifacts)} native smoke artifacts; test status pass.")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "verify":
        try:
            verify(Path(sys.argv[2]))
        except (OSError, TypeError, ValueError) as exc:
            print(f"Native evidence verification failed: {exc}", file=sys.stderr)
            raise SystemExit(1) from None
        return
    root, out = map(Path, sys.argv[1:3])
    mode, code = sys.argv[3], int(sys.argv[4])
    tracked = git(root, "ls-files", "--error-unmatch", "engine/CMakeLists.txt")
    commit = git(root, "rev-parse", "HEAD") if tracked else None
    dirty = git(root, "status", "--porcelain", "--", "engine",
                "tools/cloud/native-build.sh", "tools/cloud/native-evidence.py") if tracked else None
    files = sorted(p for p in (root / "engine" / "src").glob("*")
                   if p.is_file() and p.suffix in {".cpp", ".hpp"})
    files += sorted(p for p in (root / "engine" / "third_party").glob("*") if p.is_file())
    files += [root / p for p in ("engine/CMakeLists.txt", "tools/cloud/native-build.sh",
                                "tools/cloud/native-evidence.py")]
    logs = out / "logs"
    compiler = first_line(logs / "compiler-version.log")
    if not compiler:
        configure = logs / "configure.log"
        if configure.is_file():
            match = re.search(r"The CXX compiler identification is ([^\r\n]+)",
                              configure.read_text(encoding="utf-8", errors="replace"))
            compiler = match.group(1) if match else None
    stages = {}
    for line in (out / "stages.tsv").read_text().splitlines():
        name, exit_code = line.split("\t", 1)
        stages[name] = {"exit_code": int(exit_code), "log": "logs/" + name + ".log"}
    binary = first_line(out / "binary-path.txt")
    artifact_paths = ["native-preview.ppm", "world.save", "stages.tsv"]
    if binary and not Path(binary).is_absolute() and ".." not in Path(binary).parts:
        artifact_paths.append(binary)
    artifacts = {name: sha(out / name) for name in artifact_paths if (out / name).is_file()}
    artifacts.update({p.relative_to(out).as_posix(): sha(p)
                      for p in sorted(logs.glob("*.log")) if p.is_file()})
    benchmark = None
    if stages.get("benchmark", {}).get("exit_code") == 0:
        benchmark = json.loads((logs / "benchmark.log").read_text(encoding="utf-8"))
    manifest = {
        "schema": "livs-native-evidence-v1",
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "pass" if code == 0 else "fail",
        "exit_code": code,
        "source": {"git_commit": commit, "tracked_scope_dirty": bool(dirty) if dirty is not None else None,
                   "files": {p.relative_to(root).as_posix(): sha(p) for p in files}},
        "platform": {"os": platform.system(), "kernel": platform.release(),
                     "machine": platform.machine(), "python": platform.python_version()},
        "tools": {"build_system": mode, "compiler": compiler,
                  "cmake": first_line(logs / "cmake-version.log")},
        "checks": stages,
        "artifacts": artifacts,
        "benchmark": benchmark,
        "scope": {"renderer": "CPU software, synthetic scene",
                  "gpu": "not tested", "interactive_window": "not tested",
                  "runtime_glb_import": "not tested"},
    }
    # Build script only runs in a newly created destination.
    with (out / "native-evidence.json").open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
