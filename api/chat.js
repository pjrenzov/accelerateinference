import { inferenceRequest } from "../server/inference.js";

import { startTrace, observeStream } from "../server/trace.js";

export default {
  async fetch(request) {
    if (request.method !== "POST") return new Response(null, { status: 405, headers: { Allow: "POST" } });
    const endpoint = process.env.RAON_CHAT_ENDPOINT;
    const key = process.env.RAON_API_KEY;
    if (!endpoint || !key) return Response.json({ error: "Raon is offline. Please try again later." }, { status: 503 });

    const trace = startTrace(request);
    const data = await request.json().catch(() => null);
    const messages = data?.messages;
    if (!Array.isArray(messages) || !messages.length || messages.length > 2048 ||
        messages.some(m => !m || !["user", "assistant"].includes(m.role) || typeof m.content !== "string" || !m.content.trim()) ||
        messages.reduce((size, m) => size + Buffer.byteLength(m.content), 0) > 3500000) {
      trace.finish("rejected");
      return Response.json({ error: "Send a shorter conversation and try again." }, { status: 400 });
    }
    try {
      const upstream = await inferenceRequest(endpoint, {
        method: "POST", redirect: "error", signal: request.signal, mark: trace.mark,
        headers: { "X-Request-Id": trace.id, "X-Profile-Session": trace.session, Authorization: "Bearer " + key, "Content-Type": "application/json" },
        body: JSON.stringify({ model: "Raon-1-mini", stream: true, max_tokens: 1024,
          chat_template_kwargs: { enable_thinking: false },
          messages: messages.map(({ role, content }) => ({ role, content })) }),
      });
      if (!upstream.ok || !upstream.headers.get("content-type")?.includes("text/event-stream")) {
        trace.finish("rejected");
        if (upstream.status === 400) {
          const detail = await upstream.json().catch(() => ({}));
          const message = String(detail.error?.message ?? "");
          return Response.json({ error: /context|maximum|token/i.test(message)
            ? "The conversation exceeds this model’s 250,000-token context budget, including its reply."
            : "The model rejected this conversation." }, { status: 400 });
        }
        await upstream.body?.cancel();
        return Response.json({ error: "The inference server could not answer this request." }, { status: 502 });
      }
      return new Response(observeStream(upstream.body, trace, request.signal), { headers: { "X-Request-Id": trace.id, "Set-Cookie": `raon_session=${trace.session}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=2592000`, "Content-Type": "text/event-stream", "Cache-Control": "no-store" } });
    } catch {
      trace.finish(request.signal.aborted ? "cancelled" : "error");
      return Response.json({ error: "The inference server is unavailable." }, { status: 503 });
    }
  }
};
