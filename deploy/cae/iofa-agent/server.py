#!/usr/bin/env python3
"""CPU-only tool agent for the iofa-infra-rtp tenant.

The planner picks one allow-listed tool. User text is data for that tool.
It is never evaluated, shelled out, or sent to another service.
"""
import json
import re
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_BODY = 4096
MAX_MESSAGE = 500
MAX_NUMBERS = 20
HOST = "0.0.0.0"
PORT = 8080

NUMBER = re.compile(r"(?<![\w.])(-?\d{1,6}(?:\.\d{1,4})?)(?![\w.])")
TOKEN = re.compile(r"[a-z0-9]+")

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>IOFA agent</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 40rem; color: #1b1f23; }
  form { display: flex; gap: 0.5rem; }
  input { flex: 1; font: inherit; padding: 0.5rem; }
  button { font: inherit; padding: 0.5rem 1rem; }
  pre { background: #f4f5f6; padding: 1rem; white-space: pre-wrap; word-break: break-word; }
</style>
</head>
<body>
<h1>IOFA agent</h1>
<p>CPU tool agent on project iofa-infra-rtp. Ask for status, the UTC time, a word count, or the sum of numbers in your message.</p>
<form id="ask">
  <label for="message">Message</label>
  <input id="message" name="message" maxlength="500" required autocomplete="off">
  <button type="submit">Run</button>
</form>
<h2>Answer</h2>
<p id="answer"></p>
<h2>Steps</h2>
<pre id="steps"></pre>
<script>
const form = document.getElementById("ask");
const answer = document.getElementById("answer");
const steps = document.getElementById("steps");
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = document.getElementById("message").value;
  answer.textContent = "Running";
  steps.textContent = "";
  try {
    const response = await fetch("/v1/agent", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({ message: message })
    });
    const payload = await response.json();
    answer.textContent = payload.answer || payload.status || "No answer";
    steps.textContent = JSON.stringify(payload.steps || [], null, 2);
  } catch (_err) {
    answer.textContent = "The agent request failed.";
    steps.textContent = "";
  }
});
</script>
</body>
</html>
"""


def tokens(message):
    return set(TOKEN.findall(message.casefold()))


def service_status(_message):
    return {
        "service": "iofa-agent",
        "project": "iofa-infra-rtp",
        "cluster": "np-rtp-01",
        "gpu": False,
        "profile": "cpu",
    }


def clock(_message):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    return {"utc": now.strftime("%Y-%m-%dT%H:%M:%SZ")}


def word_count(message):
    return {"words": len(message.split())}


def sum_numbers(message):
    found = NUMBER.findall(message)[:MAX_NUMBERS]
    values = []
    for item in found:
        number = float(item) if "." in item else int(item)
        values.append(number)
    total = sum(values)
    if isinstance(total, float) and total.is_integer():
        total = int(total)
    return {"values": values, "total": total}


TOOLS = {
    "service_status": service_status,
    "clock": clock,
    "word_count": word_count,
    "sum_numbers": sum_numbers,
}


def plan(message):
    words = tokens(message)
    if words.intersection(("time", "clock", "date", "utc")):
        return "clock"
    if NUMBER.search(message) and words.intersection(("sum", "add", "total", "plus")):
        return "sum_numbers"
    if words.intersection(("count", "words", "wordcount")):
        return "word_count"
    if words.intersection(("status", "health", "gpu", "info", "cluster", "service")):
        return "service_status"
    return None


def render_answer(tool_name, result):
    if tool_name == "clock":
        return "Current UTC time is %s." % result["utc"]
    if tool_name == "word_count":
        return "That message has %s words." % result["words"]
    if tool_name == "sum_numbers":
        if not result["values"]:
            return "No numbers were found to add."
        return "The total is %s." % result["total"]
    if tool_name == "service_status":
        return (
            "Service %s on project %s, cluster %s. GPU is %s. Profile is %s."
            % (
                result["service"],
                result["project"],
                result["cluster"],
                "available" if result["gpu"] else "unavailable",
                result["profile"],
            )
        )
    return (
        "This is the CPU agent iofa-agent on project iofa-infra-rtp, "
        "cluster np-rtp-01. It has no GPU. Ask for status, the time, "
        "a word count, or a sum of numbers."
    )


def run_agent(message):
    tool_name = plan(message)
    if tool_name is None:
        return {
            "answer": render_answer(None, None),
            "steps": [{"step": "plan", "tool": "none"}],
        }
    result = TOOLS[tool_name](message)
    return {
        "answer": render_answer(tool_name, result),
        "steps": [
            {"step": "plan", "tool": tool_name},
            {"step": "act", "tool": tool_name, "result": result},
        ],
    }


def valid_message(value):
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text or len(text) > MAX_MESSAGE or "\x00" in text:
        return False
    return True


class Handler(BaseHTTPRequestHandler):
    server_version = "iofa-agent"
    sys_version = ""

    def _send(self, code, payload, content_type="application/json; charset=utf-8"):
        if isinstance(payload, str):
            body = payload.encode("utf-8")
        else:
            body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; "
            "script-src 'unsafe-inline'; form-action 'self'; "
            "base-uri 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        content_type = self.headers.get("Content-Type", "")
        if content_type.split(";", 1)[0].strip().lower() != "application/json":
            return None
        raw_length = self.headers.get("Content-Length", "")
        if not raw_length.isdigit():
            return None
        length = int(raw_length)
        if length < 2 or length > MAX_BODY:
            return None
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            return None
        if not isinstance(payload, dict) or set(payload) != {"message"}:
            return None
        message = payload["message"]
        if not valid_message(message):
            return None
        return message.strip()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/healthz", "/readyz"):
            self._send(200, {"status": "ok"})
            return
        if path == "/v1/agent":
            self._send(200, PAGE, "text/html; charset=utf-8")
            return
        self._send(404, {"status": "not_found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path != "/v1/agent":
            self._send(404, {"status": "not_found"})
            return
        message = self._read_json()
        if message is None:
            self._send(400, {"status": "bad_request"})
            return
        self._send(200, run_agent(message))

    def log_message(self, fmt, *args):
        return


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
