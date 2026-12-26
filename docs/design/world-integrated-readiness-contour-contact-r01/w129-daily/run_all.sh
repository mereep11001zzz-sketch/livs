#!/bin/sh
set -eu
for s in run history_trials outage_advice route_trials route_history route_outage; do sh w129-daily/$s.sh; done
for p in audit compare cohort_audit matched_conditions temporal test_events draw report; do python w129-daily/$p.py; done
