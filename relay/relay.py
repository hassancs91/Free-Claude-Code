"""A small relay between Claude Code and a free model.

    python relay.py              Claude Code -> relay -> OpenRouter
    python relay.py ollama       Claude Code -> relay -> Ollama on this computer

Leave it open while you work, and point Claude Code at it: "ANTHROPIC_BASE_URL": "http://127.0.0.1:9000".

It changes two things in each request and passes everything else on as it is:
  1. It removes the "safeguards" field that plan mode and auto mode add. OpenRouter answers that field
     with "402 Insufficient credits", even on a free model.
  2. It turns a system message in the middle of the conversation into a user message. Some local models,
     such as Qwen 3.5, answer one with "System message must be at the beginning".

It listens on this computer only, keeps nothing, and writes no key and no message anywhere.
"""

import http.server
import json
import sys
import urllib.error
import urllib.request

PORT = 9000
PLACES = {"openrouter": "https://openrouter.ai/api", "ollama": "http://127.0.0.1:11434"}
DROPPED_FIELDS = ("safeguards",)
DROPPED_BETAS = ("dangerous-tool-use", "afk-mode")
SKIPPED_HEADERS = ("host", "content-length", "accept-encoding", "connection")


def fix_body(body: bytes) -> bytes:
    """The request without the fields a free model's server refuses."""
    try:
        message = json.loads(body)
    except ValueError:
        return body
    if not isinstance(message, dict):
        return body
    for field in DROPPED_FIELDS:
        message.pop(field, None)
    for turn in message.get("messages") or []:
        if isinstance(turn, dict) and turn.get("role") == "system":
            turn["role"] = "user"
    return json.dumps(message).encode()


def fix_betas(value: str) -> str:
    """The list of beta features without the two that belong to the removed field."""
    return ",".join(b for b in value.split(",") if not b.strip().startswith(DROPPED_BETAS))


class Relay(http.server.BaseHTTPRequestHandler):
    upstream = PLACES["openrouter"]

    def do_POST(self) -> None:
        body = fix_body(self.rfile.read(int(self.headers.get("content-length") or 0)))
        request = urllib.request.Request(self.upstream + self.path, data=body, method="POST")
        for name, value in self.headers.items():
            if name.lower() == "anthropic-beta":
                value = fix_betas(value)
            if value and name.lower() not in SKIPPED_HEADERS:
                request.add_header(name, value)
        try:
            reply = urllib.request.urlopen(request, timeout=600)
        except urllib.error.HTTPError as error:
            reply = error  # the server's own answer, for example 429: Claude Code reads it and retries
        except OSError:
            print(f"Could not reach {self.upstream}. Is it running, and are you online?")
            self.send_error(502, "the relay could not reach the model's server")
            return
        with reply:
            self.send_response(reply.status)
            for name in ("content-type", "retry-after"):
                if reply.headers.get(name):
                    self.send_header(name, reply.headers[name])
            self.send_header("connection", "close")
            self.end_headers()
            try:
                while chunk := reply.read1(65536):
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except OSError:
                pass  # Claude Code closed the line, for example after Escape
        self.close_connection = True

    def log_message(self, *arguments: object) -> None:
        return


def main() -> None:
    name = sys.argv[1].lower() if len(sys.argv) > 1 else "openrouter"
    if len(sys.argv) > 2 or name not in PLACES:
        sys.exit("Use it like this:  python relay.py   or   python relay.py ollama")
    Relay.upstream = PLACES[name]
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Relay)
    except OSError:
        sys.exit(f"Port {PORT} is already in use. Is the relay open in another window?")
    print(f"The relay is running: http://127.0.0.1:{PORT} -> {Relay.upstream}")
    print("Leave this window open. Press Ctrl+C to stop it.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
