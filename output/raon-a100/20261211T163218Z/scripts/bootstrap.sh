set -euo pipefail
umask 077
R="$HOME/raon-experiments/20261211T163218Z"
mkdir -p "$R"/{packages,bin,build,profiler,logs,data,scripts}
cd "$R/packages"
apt-get download docker.io containerd runc > "$R/logs/packages.log" 2>&1 || { tail -12 "$R/logs/packages.log"; exit 1; }
for f in *.deb; do dpkg-deb -x "$f" "$R/packages/extracted"; done
for f in "$R"/packages/extracted/usr/bin/* "$R"/packages/extracted/usr/sbin/*; do test -x "$f" && ln -sf "$f" "$R/bin/"; done
sudo -n systemd-run --unit=raon-exp-docker --setenv="PATH=$R/bin:/usr/sbin:/usr/bin:/sbin:/bin" "$R/bin/dockerd" --host=unix:///run/raon-exp.sock --data-root="$R/docker-data" --exec-root=/run/raon-exp-docker --pidfile=/run/raon-exp-docker.pid --iptables=false --ip6tables=false --bridge=none --ip-forward=false --ip-masq=false --add-runtime=nvidia=/usr/bin/nvidia-container-runtime
for i in $(seq 1 30); do if sudo -n "$R/bin/docker" -H unix:///run/raon-exp.sock version >/dev/null 2>&1; then break; fi; sleep 1; done
sudo -n "$R/bin/docker" -H unix:///run/raon-exp.sock info --format '{{.ServerVersion}} {{.Driver}}'
