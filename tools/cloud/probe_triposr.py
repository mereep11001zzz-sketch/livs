"""Optional GPU smoke for a separately provisioned TripoSR checkout and public fixture."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    src, out = a.checkout.resolve(), a.out.resolve()
    out.mkdir(parents=False, exist_ok=False)
    result = {"status": "NOT_RUN"}
    started = time.monotonic()
    try:
        import torch
        result["torch"] = torch.__version__
        result["cuda"] = torch.version.cuda
        if not torch.cuda.is_available():
            result.update(status="UNSUPPORTED", detail="PyTorch cannot use CUDA")
            return 2
        props = torch.cuda.get_device_properties(0)
        result.update(gpu=props.name, vram_bytes=props.total_memory)
        # Use the upstream public example, never a private project input.
        example = next(iter(sorted((src/"examples").glob("*.png"))), None)
        if example is None:
            result.update(status="BLOCKED_ASSET", detail="Upstream examples/*.png missing")
            return 2
        result["revision"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=src, text=True).strip()
        with (out/"inference.log").open("w", encoding="utf-8") as log:
            proc = subprocess.run([sys.executable, str(src/"run.py"), str(example),
                "--device", "cuda:0", "--output-dir", str(out/"output"),
                "--model-save-format", "glb"], cwd=src, stdout=log,
                stderr=subprocess.STDOUT, timeout=300)
        mesh = next(iter((out/"output").rglob("*.glb")), None)
        if proc.returncode or mesh is None or mesh.stat().st_size < 20:
            result.update(status="FAILED", detail="See inference.log")
            return 1
        with mesh.open("rb") as stream:
            if stream.read(8) != b"glTF\x02\x00\x00\x00":
                result.update(status="FAILED", detail="Invalid GLB container")
                return 1
        result.update(status="PASS_INFERENCE_ONLY", glb=str(mesh.relative_to(out)),
                      detail="Inspect and reimport the visual result separately.")
        return 0
    except (OSError, ImportError, subprocess.SubprocessError, RuntimeError) as e:
        result.update(status="FAILED", detail=str(e))
        return 1
    finally:
        result["wall_seconds"] = round(time.monotonic()-started, 3)
        (out/"gpu.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    raise SystemExit(main())
