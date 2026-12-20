"""Run the actual LIVS core without loading the game project or any art."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


PROJECT = Path(__file__).resolve().parents[2]
CONFIG = """config_version=5

[application]
config/name="LIVS World Check"
config/features=PackedStringArray("4.5", "GL Compatibility")

[rendering]
renderer/rendering_method="gl_compatibility"
"""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", default=os.environ.get("GODOT", "godot"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--soak", action="store_true", help="simulate a further hour per ID")
    parser.add_argument("--slot", type=Path, help="read trace.json and restore.json here")
    parser.add_argument("--expect-build")
    parser.add_argument("--expect-models", action="store_true", help="reject proxy runs")
    args = parser.parse_args()
    engine = shutil.which(args.godot)
    if not engine:
        parser.error("provide a Godot executable with --godot")
    if (args.expect_build or args.expect_models) and not args.slot:
        parser.error("--expect-build and --expect-models require --slot")

    out = args.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.slot and out.parent == args.slot.resolve() and out.name.lower() in {
        "trace.json", "restore.json", "progress.json", "controls.json"
    }:
        parser.error("choose a report path separate from the game's own files")

    digests = {"tests/world/verify.py": sha256(Path(__file__))}
    with TemporaryDirectory(dir=out.parent, prefix=".livs-world-") as tmp:
        work = Path(tmp)
        (work / "project.godot").write_text(CONFIG, encoding="utf-8")
        for part in ("core", "tests/world"):
            (work / part).mkdir(parents=True)
            for source in sorted((PROJECT / part).glob("*.gd")):
                copy = work / part / source.name
                shutil.copyfile(source, copy)
                digests[copy.relative_to(work).as_posix()] = sha256(copy)
        command = [
            str(Path(engine).resolve()), "--headless", "--path", str(work),
            "--log-file", str(work / "godot.log"), "--script", "res://tests/world/run.gd",
            "--", "--out=report.json",
        ]
        if args.soak:
            command.append("--soak")
        if args.slot:
            for name in ("trace", "restore"):
                source = args.slot / f"{name}.json"
                if not source.is_file():
                    parser.error(f"missing host trace: {source}")
                # Read immutable copies throughout the check.
                copy = work / source.name
                shutil.copyfile(source, copy)
                digests[copy.name] = sha256(copy)
                command.append(f"--{name}={copy.name}")
            primary = args.slot / "progress.json"
            if primary.is_file():
                shutil.copyfile(primary, work / primary.name)
                digests[primary.name] = sha256(work / primary.name)
        if args.expect_build:
            command.append(f"--expect-build={args.expect_build}")
        if args.expect_models:
            command.append("--expect-models")
        proc = subprocess.run(
            command, cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", timeout=180, check=False,
        )
        result = work / "report.json"
        if not result.is_file() or "ERROR:" in proc.stdout:
            print(proc.stdout, end="", file=sys.stderr)
            print("World check did not finish cleanly.", file=sys.stderr)
            return 1
        report = json.loads(result.read_text(encoding="utf-8"))
        if args.slot:
            comparison = report["summary"]["host_comparison"]
            comparison["primary_file_matches"] = None
            if "progress.json" in digests:
                try:
                    trace, primary, restored = (
                        json.loads((work / f"{name}.json").read_text(encoding="utf-8"))
                        for name in ("trace", "progress", "restore")
                    )
                    matches = (
                        primary["format"] == 1
                        and trace["world"] == primary["world"] == restored["world"]
                    )
                except (KeyError, TypeError, ValueError):
                    matches = False
                comparison["primary_file_matches"] = matches
                if not matches:
                    for section in (comparison, report["summary"]):
                        section["pass"] = False
                        section.setdefault("issues", []).append("progress.json does not match both traces")
        report["provenance"] = {
            "engine": next((s for s in proc.stdout.splitlines() if s.startswith("Godot Engine")), ""),
            "sha256": digests,
        }
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report["summary"], ensure_ascii=False))
        return 0 if proc.returncode == 0 and report["summary"]["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
