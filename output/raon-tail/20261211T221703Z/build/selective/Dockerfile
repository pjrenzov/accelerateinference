ARG BASE=raon-exp-prof:20261211
FROM ${BASE}
ENV VLLM_USE_BREAKABLE_CUDAGRAPH=1
COPY limit.py /tmp/raon-tail-graph-limit.py
RUN python /tmp/raon-tail-graph-limit.py
