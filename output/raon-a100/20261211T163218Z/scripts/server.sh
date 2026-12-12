#!/bin/bash
set -euo pipefail
R=/home/admin2/raon-experiments/20261211T163218Z
H=/home/admin2
V=$H/raon-vllm
D=(sudo -n "$R/bin/docker" -H unix:///run/raon-exp.sock)
name=raon-dec11-experiment
cd "$R"
case "${1:-}" in
  reserve)
    test "$(systemctl is-active raon-vllm)" = active
    limit=$(( $(date -u -d '2026-12-11 19:25:00 UTC' +%s) - $(date +%s) ))
    if (( limit <= 0 )); then echo 'Experiment time budget exhausted.'; exit 1; fi
    if (( limit > 9300 )); then limit=9300; fi
    sudo -n systemd-run --unit="${RESTORE_UNIT:-raon-dec11-restore}" --on-active="${limit}s" /bin/bash "$R/scripts/server.sh" restore
    sudo -n systemctl stop raon-vllm
    ;;
  stop|restore)
    if "${D[@]}" inspect "$name" >/dev/null 2>&1; then
      "${D[@]}" stop -t 20 "$name" >/dev/null
      label=$("${D[@]}" inspect -f '{{index .Config.Labels "raon.stage"}}' "$name")
      "${D[@]}" logs "$name" >"$R/logs/$label.log" 2>&1
      "${D[@]}" inspect -f '{{json .State}} restarts={{.RestartCount}}' "$name" >"$R/logs/$label.state"
      "${D[@]}" rm "$name" >/dev/null
    fi
    if [[ $1 == restore ]]; then sudo -n systemctl start raon-vllm; fi
    ;;
  start)
    img=$2; label=$3; seqs=${4:-2}
    state="$R/data/$label"
    mkdir -p "$state"/{home,db,cache,triton,flashinfer}
    # Seed the same compiled kernels from the original installation for every cold start.
    cp -a "$H/.cache/flashinfer" "$state/cache/"
    cp -a "$H/.cache/vllm" "$state/cache/"
    for dir in .humming .tilelang; do if test -d "$H/$dir"; then cp -a "$H/$dir" "$state/home/"; fi; done
    if test -d "$H/.triton"; then cp -a "$H/.triton/." "$state/triton/"; fi
    if [[ $label != smoke-base && -d "$R/data/smoke-base/cache" ]]; then
      for dir in cache triton flashinfer; do cp -a "$R/data/smoke-base/$dir/." "$state/$dir/"; done
      for dir in .humming .tilelang; do
        if test -d "$R/data/smoke-base/home/$dir"; then cp -a "$R/data/smoke-base/home/$dir/." "$state/home/$dir/"; fi
      done
    fi
    "${D[@]}" run -d --name "$name" --label "raon.stage=$label" --runtime=nvidia --gpus all \
      --network=host --shm-size=4g --user "$(id -u admin2):$(id -g admin2)" --env-file "$V/server.env" \
      -e HF_HUB_OFFLINE=1 -e RAON_PROFILE_EVERY=0 -e RAON_PROFILE_MAX_CAPTURES=1 \
      -e LIBRARY_PATH="$V/runtime/lib/python3.12/site-packages/nvidia/cu13/lib" \
      -v /usr/local/cuda-12.9:/usr/local/cuda-12.9:ro -v /usr/local/cuda-12.9:/usr/local/cuda:ro -v "$V/Raon-1-mini:$V/Raon-1-mini:ro" -v "$V/Raon-1-mini-nvfp4:$V/Raon-1-mini-nvfp4:ro" \
      -e HOME=/experiment-home -v "$state/home:/experiment-home" -v "$state/db:/experiment-home/raon-vllm" -v "$state/cache:/experiment-home/.cache" \
      -v "$state/triton:/experiment-home/.triton" -v "$state/flashinfer:/experiment-home/.flashinfer" \
      raon-exp-"$img":20261211 vllm serve "$V/Raon-1-mini-nvfp4" --tokenizer "$V/Raon-1-mini" \
      --served-model-name Raon-1-mini --host 127.0.0.1 --port 18000 --max-model-len 250000 \
      --max-num-seqs "$seqs" --max-num-batched-tokens 1024 --gpu-memory-utilization 0.9 --enforce-eager --reasoning-parser raon_1
    for i in $(seq 1 420); do
      if curl --max-time 2 -fsS http://127.0.0.1:18000/health >/dev/null 2>&1; then date -u; exit 0; fi
      if [[ $("${D[@]}" inspect -f '{{.State.Running}}' "$name") != true ]]; then "${D[@]}" logs --tail 35 "$name"; exit 1; fi
      sleep 2
    done
    exit 1
    ;;
esac
