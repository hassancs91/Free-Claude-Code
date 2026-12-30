"""The project's own tests: python -m unittest discover tests   (no internet, no key, no model)"""

import http.server
import json
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for folder in ("relay", "search-tool", "test-tasks"):
    sys.path.insert(0, str(ROOT / folder))
import relay  # noqa: E402
import run  # noqa: E402
import search_mcp  # noqa: E402


class SettingsFiles(unittest.TestCase):
    def test_cloud_is_free_and_holds_no_key(self):
        env = json.loads((ROOT / "settings/cloud/settings.json").read_text(encoding="utf-8"))["env"]
        self.assertEqual(env["ANTHROPIC_AUTH_TOKEN"], "PASTE-YOUR-KEY-HERE")
        self.assertTrue(all(env[name].endswith(":free") for name in run.MODEL_NAMES))

    def test_local_goes_to_the_relay(self):
        settings = json.loads((ROOT / "settings/local/settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["env"]["ANTHROPIC_BASE_URL"], f"http://127.0.0.1:{relay.PORT}")
        run.check_free(settings["env"])


class RelayTest(unittest.TestCase):
    def test_only_the_two_things_change(self):
        sent = {"model": "m", "safeguards": [1], "messages": [{"role": "user"}, {"role": "system", "content": "x"}]}
        got = json.loads(relay.fix_body(json.dumps(sent).encode()))
        self.assertEqual(got, {"model": "m", "messages": [{"role": "user"}, {"role": "user", "content": "x"}]})

    def test_a_body_that_is_not_json_passes(self):
        self.assertEqual(relay.fix_body(b"hello"), b"hello")

    def test_through_the_wire(self):
        seen = {}

        class Server(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                seen["body"] = json.loads(self.rfile.read(int(self.headers["content-length"])))
                seen["beta"] = self.headers.get("anthropic-beta")
                busy = self.path == "/busy"
                self.send_response(429 if busy else 200)
                self.send_header("retry-after", "7")
                self.end_headers()
                self.wfile.write(b"answer")

            def log_message(self, *_):
                return

        servers = [http.server.ThreadingHTTPServer(("127.0.0.1", 0), kind) for kind in (Server, relay.Relay)]
        for server in servers:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        before = relay.Relay.upstream
        self.addCleanup(setattr, relay.Relay, "upstream", before)
        relay.Relay.upstream = f"http://127.0.0.1:{servers[0].server_port}"
        address = f"http://127.0.0.1:{servers[1].server_port}"
        headers = {"anthropic-beta": "good-1,afk-mode-2,dangerous-tool-use-3"}
        body = json.dumps({"safeguards": 1, "messages": []}).encode()
        with urllib.request.urlopen(urllib.request.Request(address + "/v1", body, headers)) as reply:
            self.assertEqual(reply.read(), b"answer")
        self.assertEqual((seen["body"], seen["beta"]), ({"messages": []}, "good-1"))
        with self.assertRaises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(urllib.request.Request(address + "/busy", body))
        self.assertEqual((refused.exception.code, refused.exception.headers["retry-after"]), (429, "7"))
        refused.exception.close()


class SearchTest(unittest.TestCase):
    def test_it_speaks_mcp(self):
        lines = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        ]
        done = subprocess.run(
            [sys.executable, str(ROOT / "search-tool/search_mcp.py")],
            input="\n".join(map(json.dumps, lines)),
            capture_output=True,
            text=True,
            timeout=30,
        )
        answers = [json.loads(line) for line in done.stdout.splitlines()]
        self.assertEqual([a["id"] for a in answers], [1, 2])
        self.assertEqual(answers[1]["result"]["tools"][0]["name"], "web_search")

    def test_a_result_is_read(self):
        page = '<a rel="x" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2F">A <b>title</b></a>'
        self.assertIn("1. A title\n   https://example.com/", search_mcp.results(page))
        with mock.patch.object(search_mcp, "read_page", return_value=page):
            self.assertIn("A title", search_mcp.search("x"))

    def test_a_refusal_is_said_and_not_tried_again(self):
        page = "Unfortunately, bots use DuckDuckGo too."
        with mock.patch.object(search_mcp, "read_page", return_value=page) as read:
            self.assertIn("refusing automatic searches", search_mcp.search("x"))
        self.assertEqual(read.call_count, 1)

    def test_no_internet_is_said_plainly(self):
        with mock.patch.object(search_mcp, "read_page", side_effect=OSError):
            self.assertIn("The search failed", search_mcp.search("x"))


class RunnerTest(unittest.TestCase):
    def test_the_model_stays_in_its_folder(self):
        self.assertNotIn("Write", run.TOOLS)  # allowed by name, it could write anywhere
        self.assertNotIn("Edit", run.TOOLS)

    good = {"ANTHROPIC_BASE_URL": "https://openrouter.ai/api", **{n: "maker/model:free" for n in run.MODEL_NAMES}}

    def test_free_settings_pass(self):
        run.check_free(self.good)

    def test_anything_that_could_cost_is_refused(self):
        for change in (
            {"ANTHROPIC_BASE_URL": ""},
            {"ANTHROPIC_BASE_URL": "https://api.anthropic.com"},
            {"ANTHROPIC_MODEL": "maker/model"},
            {"CLAUDE_CODE_SUBAGENT_MODEL": "maker/model"},
            {"ANTHROPIC_DEFAULT_HAIKU_MODEL": ""},
            {"ANTHROPIC_MODEL": "qwen3.5:9b"},
            {"ANTHROPIC_BASE_URL": "http://127.0.0.1:9000", "ANTHROPIC_MODEL": "maker/model"},
            {"ANTHROPIC_BASE_URL": "http://localhost.evil.com"} | {"ANTHROPIC_MODEL": "qwen3.5:9b"},
            {"ANTHROPIC_AUTH_TOKEN": "PASTE-YOUR-KEY-HERE"},
        ):
            with self.subTest(change), self.assertRaises(SystemExit):
                run.check_free({**self.good, **change})

    def test_every_task_is_complete(self):
        self.assertEqual(len(run.tasks()), 11)
        for name in run.tasks():
            task = ROOT / "test-tasks" / name
            self.assertTrue((task / "prompt.txt").is_file() or len(list(task.glob("session-*.txt"))) == 5, name)
            self.assertTrue((task / "check.py").is_file() or (task / "check.mjs").is_file(), name)

    def test_the_bugs_task_starts_broken(self):
        import shutil

        task = ROOT / "test-tasks/t2-fix-bugs"
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder) / "work"
            shutil.copytree(task / "seed", work)
            score = run.check(task, work, Path(folder), None)
        passed, total = map(int, score.splitlines()[-1].split("/"))
        self.assertEqual(total, 8)
        self.assertLess(passed, 8)


if __name__ == "__main__":
    unittest.main()
