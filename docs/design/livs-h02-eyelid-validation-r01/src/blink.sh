# Sourced by run.sh in 'blink' or 'full' mode. Compare with the registered original samples.
blink_source=$PWD
if test "$mode" = full; then blink_source="$fresh"; fi
blink_out="$out/blink"
blender_job slow-interval interval "$blink_source/focus" "$blink_source/release" "$blink_source/glide" "$blink_out" blink
for variant in focus glide; do
    blender_job "slow-$variant" studio "$blink_out/frames/$variant" expose --source "$blink_source/$variant" \
      --cases mono --frames 9 10 15 16 18 19 21 22 23 24 --shots front --res 640 304 --samples 12
done
python3 src/blink_movie.py "$blink_out" "$out/blink-slates"
for name in frames.csv interval.csv valleys.csv peaks.csv check.json; do
    cmp "blink/$name" "$blink_out/$name"
done
python3 - "$blink_out" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,'src')
from atlas import sha,rgb
q=Path(sys.argv[1])
assert sha(rgb('blink/overview.png'))==sha(rgb(q/'overview.png'))
print('BLINK comparison matched: numeric tables, 64 raw frames, overview, timing and decoded MAE')
PY
if cmp -s blink/H02-blink.mp4 "$blink_out/H02-blink.mp4"; then
    echo 'BLINK H.264 file also matched byte for byte'
else
    echo 'BLINK encoder output has different bytes'
fi
blender_job slow-window window "$blink_source" "$blink_out"
python3 src/window_plate.py "$blink_out"
for name in window.csv station.csv; do
    cmp "blink/$name" "$blink_out/$name"
done
python3 - "$blink_out" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,'src')
from atlas import sha,rgb
assert sha(rgb('blink/bounds.png'))==sha(rgb(Path(sys.argv[1])/'bounds.png'))
print('BLINK window tables and chart matched')
PY
