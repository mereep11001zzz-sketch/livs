#!/bin/bash
# Actual recovered-source replays; per-lane status recorded even if any run fails.
set -uo pipefail
P="$(cd "$(dirname "$0")" && pwd)";R="$P/readback/restored"
run(){ local k=$1;shift; "$@" >"$P/remote-$k-replay.log" 2>&1;local s=$?;echo "$s" >"$P/remote-$k-status.txt";return "$s"; }
run2(){ local k=$1;shift; "$@" >"$P/remote-$k.log" 2>&1;local s=$?;echo "$s" >"$P/remote-$k-status.txt";return "$s"; }
run native bash "$R/contract/replay.sh" &
p1=$!
(
  run climate bash "$P/root/replay_selected_science.sh" climate "$R"
  run supply bash "$P/root/replay_selected_science.sh" supply "$R"
)&
p2=$!
(
  run body bash "$P/root/replay_selected_science.sh" body "$R"
  run ai bash "$P/root/replay_selected_science.sh" ai "$R"
)&
p3=$!
(
  run2 e3-control bash "$P/root/replay_e3_controls.sh" "$R/cpu-physics"
  run2 e3-native bash "$P/root/replay_e3_native.sh" "$R"
  run e2 bash "$P/root/replay_e2.sh" "$R"
)&
p4=$!
for p in "$p1" "$p2" "$p3" "$p4";do wait "$p" || :;done
for k in native climate supply body ai e3-control e3-native e2;do printf '%s ' "$k";cat "$P/remote-$k-status.txt"||true;done
