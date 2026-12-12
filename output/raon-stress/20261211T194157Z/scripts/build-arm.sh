#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
src=$1; parent=$2; tag=$3
old=/home/admin2/raon-experiments/20261211T163218Z
docker=(sudo -n env DOCKER_BUILDKIT=0 "$old/bin/docker" -H unix:///run/raon-exp.sock)
test -s "build/$src/patch.py"
"${docker[@]}" build --network=none --build-arg "BASE=$parent" -t "$tag" "build/$src"
"${docker[@]}" image inspect "$parent" "$tag" --format '{{.Id}} {{.RepoTags}} {{json .RootFS.Layers}}' > "logs/build-$src-${parent%%:*}.identifiers"
sha256sum "build/$src/"{Dockerfile,patch.py}
