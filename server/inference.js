import http from "node:http";
import { createHash } from "node:crypto";
import { Readable } from "node:stream";
import ssh2 from "ssh2";

const paths = new Set(["/v1/chat/completions", "/v1/internal/profile"]);

export function inferenceRequest(endpoint, options) {
  const privateKey = process.env.RAON_SSH_KEY;
  if (!privateKey) return fetch(endpoint, options);

  const target = new URL(endpoint);
  if (target.origin !== "http://127.0.0.1:8000" || !paths.has(target.pathname)) throw new Error("Invalid tunnel destination");
  const connection = new ssh2.Client();
  const agent = new http.Agent();
  agent.createConnection = (_options, callback) => {
    connection.forwardOut("127.0.0.1", 0, "127.0.0.1", 8000, (error, stream) => {
      if (!error) options.mark?.("channel");
      callback(error, stream);
    });
  };
  return new Promise((resolve, reject) => {
    let upstream;
    const close = () => { agent.destroy(); connection.end(); };
    const abort = () => { upstream?.destroy(); close(); reject(new Error("Request cancelled")); };
    connection.on("error", error => { upstream?.destroy(error); reject(error); });
    connection.once("close", () => {
      options.signal.removeEventListener("abort", abort);
      if (!upstream) reject(new Error("Tunnel closed"));
    });
    connection.once("ready", () => {
      if (options.signal.aborted) return abort();
      options.mark?.("ssh");
      upstream = http.request(target, { method: options.method, headers: options.headers, agent }, response => {
        response.once("close", close);
        resolve(new Response(Readable.toWeb(response), {
          status: response.statusCode,
          headers: { "Content-Type": response.headers["content-type"] || "application/octet-stream" },
        }));
      });
      upstream.once("error", error => { close(); reject(error); });
      upstream.end(options.body);
    });
    options.signal.throwIfAborted();
    connection.connect({
      host: process.env.RAON_SSH_HOST, username: "raon-vercel", privateKey,
      readyTimeout: 12000, algorithms: { serverHostKey: ["ssh-ed25519"] },
      hostVerifier: rawKey => createHash("sha256").update(rawKey).digest("base64").replace(/=+$/, "") === process.env.RAON_SSH_HOST_PIN,
    });
    options.signal.addEventListener("abort", abort, { once: true });
  });
}
