#!/bin/bash
# Re-run actual recovered source, retaining every outcome even if some fail.
set -uo pipefail
P="$(cd "$(dirname "$0")" && pwd)";R="$P/readback/restored"
run(){ local k=$1;shift; "$@" >"$P/remote-$k-replay.log" 2>&1;local s=$?;echo "$s" >"$P/remote-$k-status.txt";return "$s"; }
run native bash "$R/contract/replay.sh" & p1=$!
(run climate bash "$R/climate/reproduce-selected.sh";run supply bash "$P/root/replay_supply.sh" "$R") & p2=$!
(run body bash "$P/root/replay_body.sh" "$R";run ai bash "$P/root/replay_ai.sh" "$R") & p3=$!
(run e3 bash "$P/root/replay_e3.sh" "$R";run e2 bash "$P/root/replay_e2.sh" "$R") & p4=$!
for p in "$p1" "$p2" "$p3" "$p4";do wait "$p"||:;done
for k in native climate supply body ai e3 e2;do printf '%s ' "$k";cat "$P/remote-$k-status.txt"||true;done
