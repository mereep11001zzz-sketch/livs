#!/usr/bin/env bash
# Run in the private Codex Cloud install script, from the root of the checkout.
set -euo pipefail
[[ "$(uname -s):$(uname -m)" == Linux:x86_64 ]] || { echo 'Use a Linux x86_64 cloud worker' >&2; exit 2; }
root="$(cd "$(dirname "$0")/../.." && pwd)"
cache="${LIVS_TOOL_CACHE:-$HOME/.cache/livs-cloud}"
mkdir -p "$cache"
cache="$(cd "$cache" && pwd)"
tmp="$(mktemp -d "$cache/setup.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
fetch() { curl --fail --show-error --silent --location --retry 2 --connect-timeout 15 --max-time 600 --proto '=https' --proto-redir '=https' --output "$2" "$1"; }
check_upstream() {
  python3 - "$1" "$2" "$3" <<'PY'
import hashlib, pathlib, sys
algorithm, manifest, name = sys.argv[1:]
entries = []
for line in pathlib.Path(manifest).read_text().splitlines():
    parts = line.split(None, 1)
    if len(parts) == 2 and parts[1].lstrip("*").removeprefix("./") == name:
        entries.append(parts[0].lower())
if len(entries) != 1:
    raise SystemExit(f"Missing or duplicate official checksum: {name}")
with open(name, "rb") as source:
    digest = hashlib.file_digest(source, algorithm).hexdigest()
if digest != entries[0]:
    raise SystemExit(f"Checksum mismatch: {name}")
print(f"{algorithm} {digest}  {name}")
PY
}
# Blender is compatible only after opening the intended authoring file; do not
# silently upgrade masters. This version is the independent Cloud tool baseline.
bv=4.5.3
ba="blender-$bv-linux-x64.tar.xz"
bu=https://download.blender.org/release/Blender4.5
if [[ ! -x "$cache/blender-$bv/blender" || ! -s "$cache/blender-$bv/VERIFIED" ]]; then
  printf "%s  %s\n" 975c58fcb244273838534bba771e64ad87739216b0f9b39a888531a49a72d845 "$ba" > blender.sums
  fetch "$bu/$ba" "$ba"
  check_upstream sha256 blender.sums "$ba" > blender.record
  mkdir blender
  tar -xJf "$ba" -C blender --strip-components=1
  cp blender.record blender/VERIFIED
  [[ ! -e "$cache/blender-$bv" ]] || { echo "Choose an empty cache: $cache/blender-$bv" >&2; exit 3; }
  mv blender "$cache/blender-$bv"
fi
gv=4.5.1
tag="$gv-stable"
ga="Godot_v${tag}_linux.x86_64.zip"
gu="https://github.com/godotengine/godot-builds/releases/download/$tag"
gd="$cache/Godot_v${tag}_linux.x86_64"
if [[ ! -x "$gd" || ! -s "$gd.VERIFIED" ]]; then
  printf "%s  %s\n" 5bccbed65a94b82c7c319fdb15719ee8113a6e503976cc54e16f1c61fe95f3d74e5e40b8449b5bb89ff7f424574c20af01a4f5ef08b389e4dc338b245185b0b9 "$ga" > godot.sums
  fetch "$gu/$ga" "$ga"
  check_upstream sha512 godot.sums "$ga" > godot.record
  unzip -q "$ga"
  install -m755 "Godot_v${tag}_linux.x86_64" "$gd"
  mv godot.record "$gd.VERIFIED"
fi
if [[ "${LIVS_INSTALL_WIN_TEMPLATES:-0}" == 1 ]]; then
  ta="Godot_v${tag}_export_templates.tpz"
  dest="${XDG_DATA_HOME:-$HOME/.local/share}/godot/export_templates/$gv.stable"
  template_hash=78ccc576e8f8bffd7ef6ad6f36ebd72a41e609a1052225a55b3407c96ea84065
  if [[ ! -f "$dest/windows_release_x86_64.exe" ]] || ! echo "$template_hash  $dest/windows_release_x86_64.exe" | sha256sum -c --status; then
    printf "%s  %s\n" 8a65c73541184fbcf1a7afedb37c9c15ed0f3babdaafe36ff47ccc515548ac84bc7563ba5b94c253e6085b121ac608b7e03d35dfc0b2c8c690a646a8755b57e5 "$ta" > godot.sums
    fetch "$gu/$ta" "$ta"
    check_upstream sha512 godot.sums "$ta" > templates.record
    unzip -p "$ta" templates/windows_release_x86_64.exe > template.exe
    echo "$template_hash  template.exe" | sha256sum -c
    mkdir -p "$dest"
    install -m644 template.exe "$dest/windows_release_x86_64.exe"
    cp templates.record "$dest/LIVS-VERIFIED"
  fi
fi
printf 'export LIVS_BLENDER=%q\nexport LIVS_GODOT=%q\n' "$cache/blender-$bv/blender" "$gd" > "$cache/env.sh"
"$cache/blender-$bv/blender" --version | sed -n '1p'
[[ "$("$gd" --version)" == 4.5.1.stable.official.f62fdbde1 ]]
echo "Setup installed; run: cd $root && source '$cache/env.sh' && bash tools/cloud/check.sh /absolute/new/evidence-directory"
