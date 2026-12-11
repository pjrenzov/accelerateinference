# Accelerate Inference

A React, TypeScript, and Vite website for Accelerate Inference with a self-hosted Raon chat client.

```sh
npm install
npm run dev -- --host 127.0.0.1
npm run build
```

## Pages

- `/` — the story: AI adapts to a company's workload, maintains its quality requirements, becomes more efficient, and creates model versions the company owns.
- `/product/` — the product: add a workload, ask the GPT plugin to integrate the model name and selected data events into a deployment repository, view signals and optimisation history, then download a model version or choose hosting.
- `/vision/` — the philosophy: context, learning from usage, quality, economics, privacy, and ownership.

- `/chat/` — multi-turn streaming chat with Raon.

All four pages are separate HTML entries in the production build. Navigation uses ordinary links and supports direct loads, reloads, and browser history. `/product/index.html` and `/vision/index.html` are supported as well.

## Design and motion

The dark interface uses off-white text, orange accents, and original SVG line drawings. Processor layers move with scroll, the adaptation diagram follows the story's chapters, and data traces move automatically while visible. The website respects the operating system's reduced-motion setting and includes a motion preference in the footer.

The Product dashboard is a clearly labelled static illustration, not a connected application. The GPT integration is described on the marketing page; this repository does not implement the plugin or inference backend.

## Source

- `src/App.tsx` — pages, navigation, and static product illustrations.
- `src/TechnicalArt.tsx` — processor, adaptation, model, and hosting line drawings.
- `src/content.ts` — contact details, product answers, and Vision chapters.
- `src/styles.css` — visual system and responsive layouts.
- `index.html`, `product/index.html`, `vision/index.html` — page-specific titles and descriptions.

Contact: **paras@xgaming.club** — Paras Jadiya, CTO, XGaming.

Visual verification is recorded in `docs/validation.json`; version 3 screenshots are in `docs/previews/`. The preceding implementation is archived in `docs/previous/version-2-source.zip`. Previous GPT imagegen and Higgsfield source assets retain their provenance in `docs/asset-provenance.json`; this design uses live vector artwork.

## Vercel

The repository includes `vercel.json` with the Vite framework preset, `npm ci` installation, `npm run build`, and `dist` output. Node.js is pinned to 24.x. The marketing pages need no environment variables.

Import the repository into Vercel with the project root set to this directory, or deploy from an authenticated terminal:

```sh
npx vercel login
npx vercel --prod
```

Home, Product, Vision, and Chat are separate HTML build entries. `trailingSlash` normalises `/product` and `/vision` to `/product/` and `/vision/`; no SPA catch-all rewrite is needed. `.vercelignore` excludes archived assets, screenshots, local agent configuration, and dependency folders from source uploads.

## Raon chat

The `/chat/` page streams multi-turn replies from the same-origin Vercel function
at `/api/chat/`. Set server-side environment variables in the Vercel project:

- `RAON_CHAT_ENDPOINT` — the upstream chat completions URL. The restricted SSH deployment uses `http://127.0.0.1:8000/v1/chat/completions`.
- `RAON_API_KEY` — the upstream credential for the inference server.

For SSH transport, set `RAON_SSH_HOST`, the sensitive multiline `RAON_SSH_KEY`, and `RAON_SSH_HOST_PIN` (the Ed25519 host key SHA-256 digest in base64 without padding). The function opens a forwarding channel for the lifetime of each stream using the restricted `raon-vercel` account.

Serve the upstream model with the alias `Raon-1-mini`. The function returns HTTP
503 while the endpoint or credential is missing. Chat history is held in the
current browser tab and sent with each turn. Run `npm run build` for the page
and `vercel dev` to exercise the function locally.

## Inference profiler

Open `/profiling/` for the six aggregate outcomes, spend, latency and throughput metrics. Select a metric, a workload, and a prompt-length or peak-concurrency cohort to inspect serving capacity. Drilling down pins the measurement window.
Vercel creates the request ID at chat handler entry and passes it to the existing
VM endpoint over SSH. An HTTP-only cookie groups turns by browser session.
The macro dashboard requests aggregates from `/api/profiling/metrics/`. The raw timeline API uses hashed aliases. The public demo includes request timing,
token counts and shared device measurements. It stores no chat content in traces.

The VM adapter in `vm/profiling/` targets KRAFTON vLLM commit `7dcdc8a`.
Copy the directory to the VM and run `runtime/bin/python profiling/install.py`
from the Raon deployment directory, then restart `raon-vllm`. Hook installation
checks source anchors and keeps backups of the original package files.
The service user writes `~/raon-vllm/profiling.sqlite` on the VM. The current
prototype has no automatic retention. The internal profile route checks the
model API credential. Vercel compiles its readings for the overview, live
and timeline endpoints. Detailed windows include up to 80 requests and 120
recent batch steps. CUDA events measure elapsed forward time on the worker
stream for a whole batch. Scheduler-issued token counts include prompt work.

TTFT runs from chat handler entry to first content observed at the backend.
Delivery speed uses generated tokens after the first content-bearing engine chunk
divided by elapsed time from first to last such chunk, summarized over successful
multi-chunk streams. Work served counts successful engine finishes and credits
their output tokens at completion. Each window compares to the immediately
preceding equal-duration window. Batch gauges for a cohort include shared work.
Prompt-cache hit rate uses tokens reused / tokens queried at admission. Attention
times by context require attributable operations and single-member batches.

For kernel diagnostics, install the updated adapter and set
`RAON_PROFILE_EVERY=N` in the worker environment (0 disables capture).
The worker profiles the first traced forward and every Nth traced forward after
that, up to `RAON_PROFILE_MAX_CAPTURES` per worker process (default 1, zero means unlimited when sampling is enabled).
PyTorch CPU/CUDA profiling requires a CUDA-enabled Kineto build and device
profiling permissions. Sampling and trace export can slow requests. Use a
diagnostic worker for performance comparisons. SQLite retains individual device
events, launch geometry, stream, and operator shapes/types where supplied.
A unique profiler external ID links a kernel to its framework operator.
CUDA graph replay can leave operators unattributed. Kernel durations can overlap.
The capacity view shows operation families and coverage. Detailed events and symbols remain in raw traces. New raw activity payloads are compressed on the VM. Hardware instruction counters require a
separate hardware-counter capture.

To populate costs, pipe trusted billing or application JSON Lines into
`runtime/bin/python profiling/import_costs.py` as the VM service user. Each line
is one final charge per request or one complete business task with its total
cost across attempts. Supply `kind` (request or task), `id`, `ended_ms` (Unix
milliseconds), `currency` (three uppercase letters), and integer `cost_micros`
(millionths of a currency unit). Tasks also require boolean `success`. Successful
chat streams expose the request key in the X-Request-Id response header.
Supply optional `workflow` on both record types and `task_id` on request charges to link them to a business task. Task cohorts use the largest observed prompt or peak concurrency among linked requests. Spend sums request charges in the selected currency. Unit cost uses total task-level spend, including failures, divided by successful tasks.
Reimporting the same kind and ID replaces the prior record. The dashboard groups
by currency and completion time, and only includes imported records.

To inspect actual hardware counters, import an Nsight Compute raw-page CSV with
its units row using `runtime/bin/python profiling/import_counters.py metrics.csv
--workload LABEL --at-ms UNIX_MILLISECONDS` (one command). Supply the workload
label and actual capture time. The raw profiling API exposes the latest 20 reports
in the window with per-launch counter names, units, raw values, and source file
SHA-256. Counter replay runs are independent of live chat batches.

For a complete, scoped diagnostic, an operator can generate a fresh 32-hex Raon
request ID beginning with `rpfeed`, create an empty service-local file named
`~/raon-vllm/diagnostic-REQUEST_ID`, and issue a short internal chat request
with that exact X-Request-Id. Every scheduled forward containing that request
is eligible for capture, including shared batches. Remove the marker when the
request finishes. The public chat handler generates its own request IDs.
