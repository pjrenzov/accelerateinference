#!/bin/bash
set -euo pipefail
root=$1
name=$2
old=/home/admin2/raon-experiments/20261211T163218Z
docker=(sudo -n "$old/bin/docker" -H unix:///run/raon-exp.sock)
if "${docker[@]}" inspect "$name" >/dev/null 2>&1; then
    test "$("${docker[@]}" inspect -f '{{index .Config.Labels "raon.capture"}}' "$name")" = "$(basename "$root")"
    "${docker[@]}" stop -t 20 "$name" >/dev/null
    "${docker[@]}" rm "$name" >/dev/null
fi
sudo -n systemctl start raon-vllm
date -u '+%FT%T.%3NZ restore' >>"$root/private/phases.log"
# Use the archived authenticated streaming verifier against the original argv/unit digests.
sudo -n -u admin2 -H python3 "$root/scripts/verify_restore.py"
