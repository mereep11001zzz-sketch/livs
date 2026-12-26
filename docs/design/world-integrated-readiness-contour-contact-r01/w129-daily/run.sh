#!/bin/sh
set -eu
B="$(pwd)"; R="$B/w129-daily/replay.py"; S="$B/w128-route/route-network.json"; U="$B/w128-utility/combined/utility-scenarios.json"; STAFF="$B/w127-staff/exact-only/staff-duty-plan.json"; F="$B/w128-facility/voluntary-mapping.json"
run() { python "$R" --access station --station-file "$S" --utility-file "$U" --staff-file "$STAFF" --scenario exact_duration_matched_75pct --mapping-file "$F" "$@"; }
run --utility normal --output baseline
run --utility power-source-outage --output baseline-power
run --utility water-source-outage --output baseline-water
