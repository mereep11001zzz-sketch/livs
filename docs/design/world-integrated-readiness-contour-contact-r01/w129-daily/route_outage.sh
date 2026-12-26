#!/bin/sh
set -eu
B="$(pwd)"; python "$B/w129-daily/replay.py" --access station --station-file "$B/w129-route/route-network.json" --utility-file "$B/w128-utility/combined/utility-scenarios.json" --staff-file "$B/w127-staff/exact-only/staff-duty-plan.json" --scenario exact_duration_matched_75pct --mapping-file "$B/w128-facility/voluntary-mapping.json" --utility power-source-outage --announced-outage-advice --output route-announced-power
