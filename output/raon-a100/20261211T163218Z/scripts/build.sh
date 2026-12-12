set -euo pipefail
R="$HOME/raon-experiments/20261211T163218Z"
D=(sudo -n env DOCKER_BUILDKIT=0 "$R/bin/docker" -H unix:///run/raon-exp.sock)
cd "$R/build"
cp -a --reflink=auto "$HOME/raon-vllm/runtime" .
cp -a "$HOME/.local/share/uv/python" .
P=runtime/lib/python3.12/site-packages
while read -r backup; do
  source="${backup%.pre-profile}.py"
  cmp "$backup" "$HOME/raon-vllm/fork/vllm/${source#"$P/vllm/"}"
  cp "$backup" "$source"
  rm "$backup"
done < <(find "$P/vllm" -name '*.pre-profile')
rm -f "$P"/raon_{profile,macro,deep}.py
find runtime -type d -name __pycache__ -prune -exec rm -rf -- {} +
cp "$R/scripts/Dockerfile.base" Dockerfile
"${D[@]}" build --network=host -t raon-exp-base:20261211 .
mkdir -p "$R/profbuild"
cp -a "$R/profiler" "$R/profbuild/"
cp "$R/scripts/Dockerfile.profiler" "$R/profbuild/Dockerfile"
"${D[@]}" build -t raon-exp-prof:20261211 "$R/profbuild"
"${D[@]}" image inspect raon-exp-base:20261211 raon-exp-prof:20261211 --format '{{.Id}} {{.RepoTags}}'
"${D[@]}" run --rm --runtime=nvidia --gpus all --network none raon-exp-base:20261211 nvidia-smi -L
