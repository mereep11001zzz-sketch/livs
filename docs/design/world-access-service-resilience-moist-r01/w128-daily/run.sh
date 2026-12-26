#!/bin/sh
# Restore every input original and invoke from parent.
set -eu
B="$(pwd)"; R="$B/w128-daily/replay.py"; S="$B/w127-station/flow-expanded.json"; U="$B/w127-utility/flow-expanded/utility-scenarios.json"; STAFF="$B/w127-staff/exact-only/staff-duty-plan.json"
run() { python "$R" --access station --station-file "$S" --utility-file "$U" --staff-file "$STAFF" --scenario exact_duration_matched_75pct "$@"; }
run --utility normal --output baseline
run --utility power-source-outage --output baseline-power
run --utility water-source-outage --output baseline-water
F="$B/w128-facility/voluntary-mapping.json"; F2="$B/w128-facility/all_roles-mapping.json"; S0="$S"; U0="$U"
U="$B/w128-utility/combined/utility-scenarios.json"
run --mapping-file "$F" --utility normal --output facility-only
run --mapping-file "$F2" --utility normal --output facility-all-consent
S="$B/w128-route/route-network.json"
run --utility normal --output route-only
run --mapping-file "$F" --utility normal --output combined
run --mapping-file "$F" --utility power-source-outage --output combined-power
run --mapping-file "$F" --utility water-source-outage --output combined-water
run --mapping-file "$F2" --utility normal --output combined-all-consent
U="$B/w128-utility/clinic-reserve/utility-scenarios.json"
run --mapping-file "$F" --utility water-source-outage --output combined-clinic-reserve
python "$B/w128-daily/audit.py"
python "$B/w128-daily/compare.py"
python "$B/w128-daily/cohort_audit.py"
python "$B/w128-daily/test_events.py"
python "$B/w128-daily/draw.py"
python "$B/w128-daily/report.py"
