import { randomUUID } from "node:crypto";
import { waitUntil } from "@vercel/functions";
import { inferenceRequest } from "./inference.js";

export function profileRequest(method, query, data) {
  const url = new URL("/v1/internal/profile", process.env.RAON_CHAT_ENDPOINT);
  url.search = query;
  return inferenceRequest(url.toString(), { method, signal: AbortSignal.timeout(15000),
    headers: { Authorization: "Bearer " + process.env.RAON_API_KEY, "Content-Type": "application/json" },
    body: data ? JSON.stringify(data) : undefined });
}

export function startTrace(request) {
  const start = performance.now();
  const id = "rp" + randomUUID().replaceAll("-", "");
  const session = request.headers.get("cookie")?.match(/(?:^|;\s*)raon_session=([a-f0-9]{16})(?:;|$)/)?.[1]
    ?? randomUUID().replaceAll("-", "").slice(0, 16);
  const values = { id };
  let finished = false;
  let settle;
  waitUntil(new Promise(resolve => { settle = resolve; }));
  const cancelled = () => finish("cancelled");
  request.signal.addEventListener("abort", cancelled, { once: true });
  function mark(name) { values[name] ??= Math.round(performance.now() - start); }
  function finish(outcome) {
    if (finished) return;
    finished = true;
    mark("duration");
    request.signal.removeEventListener("abort", cancelled);
    void profileRequest("POST", "", { ...values, outcome })
      .then(response => response.body?.cancel()).catch(() => {}).finally(settle);
  }
  return { id, session, mark, finish };
}

// Observe only stream metadata; conversation text passes through without storage.
export function observeStream(body, trace, signal) {
  const reader = body.getReader(), decoder = new TextDecoder();
  let pending = "", doneMarker = false;
  const abort = () => { trace.finish("cancelled"); void reader.cancel().catch(() => {}); };
  signal.addEventListener("abort", abort, { once: true });
  return new ReadableStream({
    async pull(controller) {
      try {
        const result = await reader.read();
        if (result.done) {
          signal.removeEventListener("abort", abort);
          trace.finish(doneMarker ? "complete" : "interrupted"); controller.close(); return;
        }
        pending += decoder.decode(result.value, { stream: true });
        const lines = pending.split("\n");
        pending = lines.pop() ?? "";
        for (const line of lines) {
          if (!line.startsWith("data:")) continue;
          const payload = line.slice(5).trim();
          if (payload === "[DONE]") { doneMarker = true; continue; }
          try { if (JSON.parse(payload).choices?.some(c => c.delta?.content)) trace.mark("first"); } catch {}
        }
        controller.enqueue(result.value);
      } catch (err) {
        signal.removeEventListener("abort", abort); trace.finish("interrupted"); controller.error(err);
      }
    },
    cancel() { signal.removeEventListener("abort", abort); trace.finish("cancelled"); return reader.cancel(); },
  });
}
