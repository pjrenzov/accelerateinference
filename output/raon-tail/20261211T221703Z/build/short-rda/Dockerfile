ARG BASE=raon-exp-prof:20261211
FROM ${BASE}
COPY short-rda.patch source.sha256 /tmp/raon-tail/
RUN cd "$(python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')/vllm/models/raon1_mini" && sha256sum -c /tmp/raon-tail/source.sha256 && patch -p1 < /tmp/raon-tail/short-rda.patch
