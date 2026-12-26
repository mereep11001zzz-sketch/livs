#!/bin/sh
# Invoke from scratch parent containing all versioned source folders, raw JSON or decompressed copies.
set -eu
P="$(pwd)/w127-daily"; R="$P/replay.py"; S="$(pwd)/w127-station"; U="$(pwd)/w127-utility"; STAFF="$(pwd)/w127-staff/staff-duty-plan.json"
python "$R" --access station --utility normal --output baseline
python "$R" --access station --staff-file "$STAFF" --scenario matched_staggered_75pct --utility normal --output staff-only
python "$R" --access station --staff-file "$STAFF" --scenario staggered_75pct --utility normal --output staff-stagger
python "$R" --access station --station-file "$S/queue-expanded.json" --utility normal --output queue-old-utility
python "$R" --access station --station-file "$S/queue-expanded.json" --utility-file "$U/queue-expanded/utility-scenarios.json" --utility normal --output queue-only
python "$R" --access station --station-file "$S/flow-expanded.json" --utility-file "$U/flow-expanded/utility-scenarios.json" --utility normal --output station-only
python "$R" --access station --station-file "$S/flow-expanded.json" --utility-file "$U/flow-expanded/utility-scenarios.json" --staff-file "$STAFF" --scenario matched_75pct --utility normal --output combined-matched-only
python "$R" --access station --station-file "$S/flow-expanded.json" --utility-file "$U/flow-expanded/utility-scenarios.json" --staff-file "$STAFF" --scenario matched_staggered_75pct --utility normal --output combined
python "$R" --access station --station-file "$S/flow-expanded.json" --utility-file "$U/flow-expanded/utility-scenarios.json" --staff-file "$STAFF" --scenario matched_staggered_75pct --utility power-source-outage --output combined-power
python "$R" --access station --station-file "$S/flow-expanded.json" --utility-file "$U/flow-expanded/utility-scenarios.json" --staff-file "$(pwd)/w127-staff/exact/staff-duty-plan.json" --scenario exact_duration_matched_staggered_75pct --utility normal --output combined-exact
python "$R" --access station --station-file "$S/flow-expanded.json" --utility-file "$U/flow-expanded/utility-scenarios.json" --staff-file "$(pwd)/w127-staff/exact-only/staff-duty-plan.json" --scenario exact_duration_matched_75pct --utility normal --output combined-exact-only
python "$P/audit.py"
python "$P/compare.py"
python "$P/test_events.py"
python "$P/draw.py"
