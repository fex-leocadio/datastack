#!/usr/bin/env python3
"""A local fake of the Messages API, for a zero-cost rehearsal of the E2E plumbing.

It plays a fixed script: the n-th answer of the main conversation is the n-th step of the script
(a tool call, several tool calls in one message, or a final text), chosen by how many tool results the request
already carries. Every
other request (titles, token counts) gets a short text. No model, no verdict: a rehearsal proves
that the runner launches, clicks, saves and counts; it proves nothing about a skill or about the
auto mode classifier.

    DS_FAKE_SCRIPT=<json file> DS_FAKE_PORT=8787 DS_FAKE_LOG=<file> python3 tests/e2e/fake_api.py
"""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("DS_FAKE_PORT", "8787"))
SCRIPT = json.loads(open(os.environ["DS_FAKE_SCRIPT"]).read()) if os.environ.get("DS_FAKE_SCRIPT") else [{"text": "done"}]
LOG = os.environ.get("DS_FAKE_LOG")


def sse(events) -> bytes:
    return "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events).encode()


def calls_of(step: dict) -> list[dict]:
    """The tool calls of one step: `{"tool": name, "input": {...}}` is one; `{"tools": [...]}` is several in the same
    message (parallel calls: the host asks about each before it runs any, "Tool use … 2 of 2")."""
    return list(step["tools"]) if "tools" in step else ([step] if "tool" in step else [])


def step_at(script: list, n: int) -> dict:
    """The step to answer with when the conversation already carries `n` tool results: the first one not yet used up."""
    used = 0
    for step in script:
        if used >= n:
            return step
        used += len(calls_of(step))
    return script[-1]


def tool_results(messages: list) -> int:
    return sum(1 for m in messages if m.get("role") == "user" and isinstance(m.get("content"), list)
               for c in m["content"] if isinstance(c, dict) and c.get("type") == "tool_result")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._json(404, {"type": "error", "error": {"type": "not_found_error", "message": "fake"}})

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", 0)))
        try:
            req = json.loads(body)
        except json.JSONDecodeError:
            req = {}
        names = [t.get("name") for t in req.get("tools", []) if isinstance(t, dict)]
        main = "Bash" in names
        n = tool_results(req.get("messages", []))
        if LOG:
            with open(LOG, "a") as f:
                f.write(json.dumps({"path": self.path, "model": req.get("model"), "main": main, "tool_results": n,
                                    "n_tools": len(names), "stream": bool(req.get("stream"))}) + "\n")
        if not self.path.startswith("/v1/messages"):
            return self._json(404, {"type": "error", "error": {"type": "not_found_error", "message": "fake"}})
        if self.path.startswith("/v1/messages/count_tokens"):
            return self._json(200, {"input_tokens": 10})
        step = step_at(SCRIPT, n) if main else {"text": "ok"}
        if calls_of(step):
            blocks = [{"type": "tool_use", "id": f"toolu_fake_{n + i:02d}", "name": c["tool"], "input": c["input"]} for i, c in enumerate(calls_of(step))]
            stop = "tool_use"
        else:
            blocks, stop = [{"type": "text", "text": step["text"]}], "end_turn"
        model = req.get("model", "fake")
        usage = {"input_tokens": 10, "output_tokens": 5}
        if not req.get("stream"):
            return self._json(200, {"id": f"msg_fake_{n:02d}", "type": "message", "role": "assistant", "model": model, "content": blocks,
                                    "stop_reason": stop, "stop_sequence": None, "usage": usage})
        events = [("message_start", {"type": "message_start", "message": {"id": f"msg_fake_{n:02d}", "type": "message", "role": "assistant",
                                                                          "model": model, "content": [], "stop_reason": None,
                                                                          "stop_sequence": None, "usage": usage}})]
        for i, b in enumerate(blocks):
            if b["type"] == "text":
                events.append(("content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}}))
                events.append(("content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": b["text"]}}))
            else:
                events.append(("content_block_start", {"type": "content_block_start", "index": i,
                                                       "content_block": {"type": "tool_use", "id": b["id"], "name": b["name"], "input": {}}}))
                events.append(("content_block_delta", {"type": "content_block_delta", "index": i,
                                                       "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"])}}))
            events.append(("content_block_stop", {"type": "content_block_stop", "index": i}))
        events.append(("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 5}}))
        events.append(("message_stop", {"type": "message_stop"}))
        payload = sse(events)
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("content-length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
