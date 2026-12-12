#!/bin/bash
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
p=$root/private
old=$HOME/raon-experiments/20261211T163218Z
v=$HOME/raon-vllm
id=$(basename "$root")
name=raon-capture-${id,,}
unit=raon-evidence-${id,,}
docker=(sudo -n "$old/bin/docker" -H unix:///run/raon-exp.sock)
image=sha256:0d2697995c9ad5436b4f0bb73d4063397e1f2094faf8e059dc2704266c87f9c1
site=$v/runtime/lib/python3.12/site-packages
mkdir -p "$p"/{logs,snapshots}
stamp(){ date -u "+%FT%T.%3NZ $*" >>"$p/phases.log"; }
if [[ ${1:-} == restore ]]; then
    # This is also called by a root-owned timer, with explicit evidence paths.
    bash "$root/scripts/restore.sh" "$root" "$name"
    exit
fi
test ! -e "$p/started"
touch "$p/started"
test ! -S /run/raon-exp.sock
sudo -n systemd-run --unit="$unit-docker" --setenv="PATH=$old/bin:/usr/sbin:/usr/bin:/sbin:/bin" "$old/bin/dockerd" --host=unix:///run/raon-exp.sock --data-root="$old/docker-data" --exec-root=/run/raon-exp-docker --pidfile=/run/raon-exp-docker.pid --iptables=false --ip6tables=false --bridge=none --ip-forward=false --ip-masq=false --add-runtime=nvidia=/usr/bin/nvidia-container-runtime
cleanup(){
    rc=$?
    trap - EXIT
    if [[ -f "$p/reserved" ]]; then
        bash "$root/scripts/restore.sh" "$root" "$name" || exit 91
        sudo -n systemctl stop "$unit-guard.timer" || true
    fi
    sudo -n systemctl stop "$unit-docker.service"
    exit "$rc"
}
trap cleanup EXIT
for i in {1..40}; do "${docker[@]}" info >/dev/null 2>&1 && break; sleep 1; done
test -z "$("${docker[@]}" ps -q)"
test "$("${docker[@]}" image inspect -f '{{.Id}}' raon-exp-prof:20261211)" = "$image"
test "$("${docker[@]}" image inspect -f '{{.Id}}' raon-exp-base:20261211)" = sha256:6531def238ce9cb5c47dd4eb59efe5597d82f2bb39218bc3b00bd5500ea6df6a
for file in raon_deep.py raon_profile.py raon_macro.py; do
    "${docker[@]}" run --rm --network=none "$image" cat "$site/$file" >"$p/$file"
done
python3 scripts/preflight.py
test -s archive-audit.json
test "$(nvidia-smi --query-gpu=uuid --format=csv,noheader)" = GPU-c389ffad-10db-1982-4d4f-6933297fb639
function idle(){
    systemctl is-active --quiet raon-vllm
    gpu_pids=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader)
    test -n "$gpu_pids"
    for pid in $gpu_pids; do grep -q '/raon-vllm.service$' "/proc/$pid/cgroup" || return 1; done
    curl -fsS --max-time 5 http://127.0.0.1:8000/metrics | awk '/^vllm:num_requests_(running|waiting)\{/{n++; busy+=$NF} /^vllm:request_success_total\{/{done+=$NF} END{if(n!=2 || busy!=0)exit 1; print done+0}'
}
initial=$(idle)
sleep 8
test "$(idle)" = "$initial"
test -z "$(ss -Hln 'sport = :18001')"
sudo -n systemd-run --unit="$unit-guard" --on-active=75min /bin/bash "$root/scripts/restore.sh" "$root" "$name"
systemctl is-active --quiet "$unit-guard.timer"
touch "$p/reserved"
stamp reserve
sudo -n systemctl stop raon-vllm
for label in monitor diag97 diag193 diag124 diag256; do
    state=$p/data/$label
    mkdir -p "$state"/{home,db,cache,triton,flashinfer}
    for dir in home cache triton flashinfer; do cp -a "$old/data/smoke-base/$dir/." "$state/$dir/"; done
    extra=()
    if [[ $label != monitor ]]; then extra+=(-v "$p/bounded.py:$site/raon_deep.py:ro"); fi
    stamp "start $label"
    "${docker[@]}" run -d --name "$name" --label "raon.capture=$id" --runtime=nvidia --gpus all --network=host --shm-size=4g \
      --user "$(id -u):$(id -g)" --env-file "$v/server.env" -e HF_HUB_OFFLINE=1 -e RAON_PROFILE_EVERY=0 \
      -e LIBRARY_PATH="$site/nvidia/cu13/lib" -e HOME=/experiment-home \
      -v "$state/home:/experiment-home" -v "$state/db:/experiment-home/raon-vllm" -v "$state/cache:/experiment-home/.cache" \
      -v "$state/triton:/experiment-home/.triton" -v "$state/flashinfer:/experiment-home/.flashinfer" "${extra[@]}" \
      -v /usr/local/cuda-12.9:/usr/local/cuda-12.9:ro -v /usr/local/cuda-12.9:/usr/local/cuda:ro \
      -v "$v/Raon-1-mini:$v/Raon-1-mini:ro" -v "$v/Raon-1-mini-nvfp4:$v/Raon-1-mini-nvfp4:ro" \
      "$image" vllm serve "$v/Raon-1-mini-nvfp4" --tokenizer "$v/Raon-1-mini" --served-model-name Raon-1-mini --host 127.0.0.1 --port 18001 \
      --max-model-len 100128 --max-num-seqs 256 --max-num-batched-tokens 4096 --enable-prefix-caching --enable-chunked-prefill \
      --gpu-memory-utilization 0.78 --async-scheduling --reasoning-parser raon_1 >/dev/null
    for i in {1..300}; do
        curl -fsS --max-time 2 http://127.0.0.1:18001/health >/dev/null 2>&1 && break
        test "$("${docker[@]}" inspect -f '{{.State.Running}}' "$name")" = true
        sleep 2
    done
    curl -fsS http://127.0.0.1:18001/health >/dev/null
    "${docker[@]}" inspect -f '{{.Image}} {{json .Config.Cmd}}' "$name" >"$p/logs/$label-launch.txt"
    "${docker[@]}" logs "$name" 2>&1 | python3 scripts/logcheck.py "$p/logs/$label-engine.json" ready
    stamp "ready $label"
    "$v/runtime/bin/python" -B -u scripts/replay.py "$label"
    sleep 1
    "${docker[@]}" logs "$name" 2>&1 | python3 scripts/logcheck.py "$p/logs/$label-health.json" finished
    "${docker[@]}" stop -t 20 "$name" >/dev/null
    python3 scripts/snapshot.py "$label"
    "${docker[@]}" rm "$name" >/dev/null
    stamp "stop $label"
done
