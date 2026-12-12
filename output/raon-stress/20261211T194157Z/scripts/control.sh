#!/bin/bash
set -euo pipefail
H=/home/admin2
R=$H/raon-experiments/20261211T194157Z
OLD=$H/raon-experiments/20261211T163218Z
V=$H/raon-vllm
D=(sudo -n "$OLD/bin/docker" -H unix:///run/raon-exp.sock)
name=raon-context-stress
cd "$R"
case "$1" in
 daemon)
   if ! "${D[@]}" info >/dev/null 2>&1; then
     sudo -n systemd-run --unit=raon-context-docker --setenv="PATH=$OLD/bin:/usr/sbin:/usr/bin:/sbin:/bin" "$OLD/bin/dockerd" --host=unix:///run/raon-exp.sock --data-root="$OLD/docker-data" --exec-root=/run/raon-exp-docker --pidfile=/run/raon-exp-docker.pid --iptables=false --ip6tables=false --bridge=none --ip-forward=false --ip-masq=false --add-runtime=nvidia=/usr/bin/nvidia-container-runtime
   fi
   for i in $(seq 1 30); do "${D[@]}" info >/dev/null 2>&1 && break; sleep 1; done
   "${D[@]}" image inspect raon-exp-base:20261211 raon-exp-prof:20261211 --format '{{.Id}} {{.RepoTags}}'
   ;;
 reserve)
   systemctl is-active --quiet raon-vllm
   curl -fsS http://127.0.0.1:8000/metrics | awk '/^vllm:num_requests_(running|waiting)\{/{n++;sum+=$NF} END{exit !(n==2 && sum==0)}'
   sudo -n systemd-run --unit="raon-context-guard-$2" --on-active=150min /bin/bash "$R/scripts/control.sh" restore
   sudo -n systemctl stop raon-vllm
   ;;
 stop|restore)
   if "${D[@]}" inspect "$name" >/dev/null 2>&1; then
     label=$("${D[@]}" inspect -f '{{index .Config.Labels "raon.stage"}}' "$name")
     "${D[@]}" stop -t 20 "$name" >/dev/null || true
     "${D[@]}" logs "$name" >"$R/logs/$label.log" 2>&1
     "${D[@]}" inspect -f '{{json .State}} {{.RestartCount}}' "$name" >"$R/logs/$label.state"
     "${D[@]}" rm "$name"
   fi
   if [[ "$1" == restore ]]; then sudo -n systemctl start raon-vllm; fi
   ;;
 start)
   image=$2; label=$3
   state="$R/data/$label"
   mkdir -p "$state"/{home,db,cache,triton,flashinfer}
   for dir in home cache triton flashinfer; do cp -a "$OLD/data/smoke-base/$dir/." "$state/$dir/"; done
   extra=()
   if [[ ${RAON_GRAPH_MODE:-auto} == eager ]]; then extra+=(--enforce-eager); fi
   if [[ -n ${RAON_COMPILE_CONFIG:-} ]]; then extra+=(--compilation-config "$RAON_COMPILE_CONFIG"); fi
   "${D[@]}" run -d --name "$name" --label "raon.stage=$label" --runtime=nvidia --gpus all --network=host --shm-size=4g \
     --user "$(id -u admin2):$(id -g admin2)" --env-file "$V/server.env" -e HF_HUB_OFFLINE=1 -e RAON_PROFILE_EVERY=0 \
     -e LIBRARY_PATH="$V/runtime/lib/python3.12/site-packages/nvidia/cu13/lib" -e HOME=/experiment-home \
     -v "$state/home:/experiment-home" -v "$state/db:/experiment-home/raon-vllm" -v "$state/cache:/experiment-home/.cache" \
     -v "$state/triton:/experiment-home/.triton" -v "$state/flashinfer:/experiment-home/.flashinfer" \
     -v /usr/local/cuda-12.9:/usr/local/cuda-12.9:ro -v /usr/local/cuda-12.9:/usr/local/cuda:ro \
     -v "$V/Raon-1-mini:$V/Raon-1-mini:ro" -v "$V/Raon-1-mini-nvfp4:$V/Raon-1-mini-nvfp4:ro" \
     "$image" vllm serve "$V/Raon-1-mini-nvfp4" --tokenizer "$V/Raon-1-mini" --served-model-name Raon-1-mini --host 127.0.0.1 --port 18001 \
     --max-model-len 100128 --max-num-seqs "${RAON_SLOTS:-256}" --max-num-batched-tokens 4096 --enable-prefix-caching --enable-chunked-prefill \
     --gpu-memory-utilization 0.78 --async-scheduling "${extra[@]}" --reasoning-parser raon_1
   for i in $(seq 1 1200); do
      if curl -fsS --max-time 2 http://127.0.0.1:18001/health >/dev/null 2>&1; then exit 0; fi
      if [[ $("${D[@]}" inspect -f '{{.State.Running}}' "$name") != true ]]; then "${D[@]}" logs --tail 25 "$name"; exit 1; fi
      sleep 2
   done; exit 1
   ;;
esac
