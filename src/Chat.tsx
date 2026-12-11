import { useRef, useState } from "react";
import type { FormEvent } from "react";

type Message = { role: "user" | "assistant"; content: string };

export default function Chat() {
  const [history, setHistory] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [reply, setReply] = useState("");
  const [pending, setPending] = useState("");
  const [error, setError] = useState("");
  const active = useRef<AbortController | null>(null);

  async function send(event: FormEvent) {
    event.preventDefault();
    const question = draft.trim();
    if (!question || active.current) return;
    const controller = new AbortController();
    active.current = controller;
    const messages: Message[] = [...history, { role: "user", content: question }];
    setPending(question); setError(""); setReply(""); setDraft("");
    try {
      const response = await fetch("/api/chat/", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages }), signal: controller.signal,
      });
      if (!response.ok) throw new Error((await response.json().catch(() => null))?.error || "Chat is unavailable.");
      if (!response.body) throw new Error("The response stream is unavailable.");
      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "", answer = "", complete = false;
      try {
        while (!complete) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += value;
          const lines = buffer.split("\n");
          buffer = lines.pop() ?? "";
          for (const line of lines) {
            if (!line.startsWith("data:")) continue;
            const payload = line.slice(5).trim();
            if (payload === "[DONE]") { complete = true; break; }
            const chunk = JSON.parse(payload);
            if (chunk.error) throw new Error("Generation failed.");
            const text = chunk.choices?.[0]?.delta?.content;
            if (text) { answer += text; setReply(answer); }
          }
        }
      } finally { await reader.cancel(); }
      if (!complete || !answer.trim()) throw new Error("The model stream ended without a complete reply.");
      setHistory([...messages, { role: "assistant", content: answer }]);
    } catch (cause) {
      setDraft(question);
      if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : "Chat is unavailable.");
    } finally {
      active.current = null; setPending(""); setReply("");
    }
  }
  return <section className="raon-chat wrap">
    <h1>Raon<span> Chat</span></h1>
    <div className="chat-thread" aria-label="Conversation">
      {history.map((m, i) => <article key={i}><strong>{m.role === "user" ? "You" : "Raon-1 mini"}</strong><p>{m.content}</p></article>)}
      {pending && <><article><strong>You</strong><p>{pending}</p></article><article><strong>Raon-1 mini</strong><p>{reply || "Generating…"}</p></article></>}
    </div>
    <form onSubmit={send}>
      <label htmlFor="raon-message">Your message</label>
      <textarea id="raon-message" rows={3} maxLength={3500000} placeholder="Ask Raon a question…" value={draft} disabled={!!pending} onChange={e => setDraft(e.target.value)} />
      {error && <p role="alert">{error}</p>}
      {pending ? <button type="button" onClick={() => active.current?.abort()}>Stop response</button> : <button disabled={!draft.trim()}>Send message</button>}
      {!!history.length && !pending && <button type="button" onClick={() => { setHistory([]); setDraft(""); setError(""); }}>New chat</button>}
    </form>
  </section>;
}
