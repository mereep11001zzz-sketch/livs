# Sourced by run.sh after successful regeneration. Captures full current evidence, not historic failures.
data="$out/data"
media="$out/media"
mkdir -p "$data"/{scene,axes,preview,focus,release,glide,partial} "$media"/{raw,focus,release/before,release/after,glide,partial,preview}
blender_job recompute sweep "$data"
blender_job readall studio "$data/scene" verify --source "$fresh/originals" --cases "${cases[@]}"
blender_job ordered continuity "$fresh/originals" "$data/continuity" data/scene
blender_job anchors registration "$fresh/originals" "$data/registration.csv"
blender_job measure targets "$data/axes"
python3 src/color_boundary.py "$data/color-boundary.csv"
cp "$fresh/focus/"*.json "$fresh/focus/registration.csv" "$data/focus/"
cp "$fresh/partial/"*.csv "$data/partial/"
blender_job roots groom_check "$fresh/focus" "$fresh/focus" "$data/focus"
blender_job mid release_check "$fresh/focus" "$fresh/release" "$data/release"
blender_job early release_check "$fresh/focus" "$fresh/glide" "$data/glide" glide
blender_job curve interval "$fresh/focus" "$fresh/release" "$fresh/glide" "$data/glide"
for phase in originals focus release partial glide; do
    side="$data/$phase"
    if test "$phase" = originals; then side="$data"; fi
    blender_job "sections-$phase" sections "$fresh/$phase" "$side/sections"
    blender_job "pairs-$phase" intersections "$fresh/$phase" "$side/sections"
    python3 src/inventory.py "$fresh/$phase" "$side/mcp" > "$out/logs/mcp-$phase.log"
done
blender_job view studio "$media/raw" proof --source "$fresh/originals" --cases "${cases[@]}"
blender_job hi studio "$media/raw" expose --source "$fresh/originals" --shots front --res 1280 608 --samples 56
blender_job poses studio "$media/raw" proof --source "$fresh/originals" --mode still --cases mono mix
blender_job axes studio "$out/axes" axes --res 352 216 --samples 8
python3 src/atlas.py "$out/axes" "$data/axes" "$media" "$data/axes"
blender_job series studio "$out/motion" proof --source "$fresh/originals" --cases base --mode animate --res 640 304 --samples 12
for p in M01 F01; do
    for t in 001 012 014 037 063 096; do
        cp "$out/motion/$p-base-$t.png" "$media/raw/$p-base-pose$t.png"
    done
done
python3 src/film.py "$out/motion" "$data/scene" "$media" "$out/slates"
blender_job quick preview "$media/preview" "$fresh/originals"
cp "$media/preview/preview.csv" "$data/preview/"
blender_job polish focus_render "$fresh/focus" "$media/focus" study
blender_job finished focus_render "$fresh/focus" "$media/focus" hero
blender_job before focus_render "$fresh/focus" "$media/release/before" before
blender_job after focus_render "$fresh/release" "$media/release/after" release
blender_job open-f focus_render "$fresh/focus" "$media/release/before" opening
blender_job open-r focus_render "$fresh/release" "$media/release/after" opening
blender_job slide focus_render "$fresh/glide" "$media/glide" glide
blender_job covered hood "$fresh/originals" "$fresh/partial" render
cp "$fresh/partial/"*.png "$media/partial/"
mkdir -p "$media"/{paired,edge,corner,tone}
blender_job match anchor "$fresh" "$media/paired" 35 render "$fresh/paired"
blender_job corner corner "$fresh/focus" "$media/corner" render "$fresh/corner"
blender_job edge edge "$fresh" "$media/edge" render "$fresh/edge"
blender_job finish-tone tone "$fresh" "$media/tone" render "$fresh/tone"
for phase in paired corner edge tone; do
    mkdir -p "$data/$phase"
    cp "$fresh/$phase/"*.csv "$fresh/$phase/"*.json "$data/$phase/"
    python3 src/inventory.py "$fresh/$phase" "$data/$phase/mcp" > "$out/logs/mcp-$phase.log"
done
blender_job pairsections sections "$fresh/paired" "$data/paired/sections"
blender_job pairdetails intersections "$fresh/paired" "$data/paired/sections"
python3 src/refinements.py "$media" "$data"
python3 src/appearance.py "$media" "$data"
python3 src/swatches.py "$media" "$data"
python3 src/plates.py intro "$media/raw" "$data" "$media"
python3 src/plates.py views "$media/raw" "$data" "$media"
python3 src/cutsheets.py "$data" "$media"
python3 src/compare.py "$media" "$data"
python3 src/full_diff.py "$out"
