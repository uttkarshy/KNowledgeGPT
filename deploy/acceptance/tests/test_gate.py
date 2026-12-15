"""No network. Exercise policy failures with synthetic input only."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gate
from simulator import simulate

FAKE = b"offline.fixture-no-provider-secret"
CHAT = "/v1/" + gate.CHAT
EMBED = "/v1/" + gate.EMBED
BATCH = EMBED + ":batchEmbedContents"
GENERATE = CHAT + ":streamGenerateContent?alt=sse"
PART = {"parts": [{"text": "Sources: fixture"}], "role": "user"}
ITEM = {"model": gate.EMBED, "taskType": "RETRIEVAL_QUERY",
        "outputDimensionality": 1536, "content": PART}
STREAM = {"contents": [PART], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 768},
          "systemInstruction": {"parts": [{"text": "You are KnowledgeGPT"}]}}


class Policy(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "report"
        self.calls = []
        self.events = "oom 0\noom_kill 0\noom_group_kill 0\n"
        self.file = self.path.with_name("memory.events")
        self.file.write_text(self.events)
        events = patch.object(gate, "EVENTS", self.file)
        events.start()
        self.addCleanup(events.stop)

    def test_memory_failure_stops_before_another_attempt(self):
        for data in ("oom 1", "oom_kill 1", "oom_group_kill 1", "missing", ""):
            with self.subTest(event=data):
                budget = self.fixture()
                before = len(self.calls)
                self.file.write_text(self.events.replace(data[:-1] + "0", data) if " " in data else data)
                with self.assertRaises((ValueError, KeyError)):
                    budget.request("POST", GENERATE, json.dumps(STREAM).encode())
                self.file.write_text(self.events)
                with self.assertRaises(ValueError):
                    budget.request("POST", GENERATE, json.dumps(STREAM).encode())
                self.assertTrue(budget.failed)
                self.assertEqual(len(self.calls), before)

    def fixture(self, auth=True):
        def mocked(*args):
            self.calls.append(args[2])
            return simulate(*args)
        b = gate.Budget(FAKE, mocked, self.path)
        if auth:
            for path in (CHAT, EMBED):
                b.request("GET", path, b"")
        return b

    def test_dotted_input_and_rejection_of_control_characters(self):
        gate.validate_key(FAKE)
        gate.validate_key(b"test." + b"x" * 300)
        for value in (b"", b"short", FAKE + b" ", FAKE + b"\r\n", FAKE + b":", b"x" * 1025):
            with self.assertRaises(ValueError):
                gate.validate_key(value)

    def test_exact_caps(self):
        b = self.fixture()
        for _ in range(8):
            b.request("POST", BATCH, json.dumps({"requests": [ITEM]}).encode())
        for _ in range(2):
            b.request("POST", GENERATE, json.dumps(STREAM).encode())
        self.assertEqual(len(self.calls), 12)
        with self.assertRaises(ValueError):
            b.request("POST", GENERATE, json.dumps(STREAM).encode())
        self.assertEqual(len(self.calls), 12)
        self.assertNotIn(FAKE, self.path.read_bytes())

    def test_no_wrong_dimensions_nested_model_tools_or_paid_fallback(self):
        for path, body in [
            (BATCH, {"requests": [dict(ITEM, outputDimensionality=3072)]}),
            (BATCH, {"requests": [dict(ITEM, model="another-model")]}),
            (BATCH, {"requests": [ITEM] * 5}),
            (BATCH, {"requests": [dict(ITEM, content={"parts": [{"fileData": {}}]})]}),
            (GENERATE, dict(STREAM, tools=[{}])),
            (GENERATE, dict(STREAM, generationConfig={"temperature": 1, "maxOutputTokens": 769})),
            (GENERATE + "&x=y", STREAM), ("https://example.org/", STREAM),
            (CHAT + ":generateContent", STREAM),
        ]:
            b = self.fixture()
            before = len(self.calls)
            with self.assertRaises((ValueError, KeyError)):
                b.request("POST", path, json.dumps(body).encode())
            self.assertEqual(len(self.calls), before)

    def test_closed_on_provider_error_no_redirect_retry_or_echo(self):
        for status in (200, 302, 401, 403, 429, 500, 503):
            b = self.fixture(False)
            with patch.object(b, "transport", return_value=(status, FAKE)) as send:
                for _ in range(2):
                    with self.assertRaises(ValueError):
                        b.request("GET", CHAT, b"")
                self.assertEqual(send.call_count, 1)
                self.assertEqual(b.counts["models"], 1)

    def test_request_budget_independent_of_text_cap(self):
        b = self.fixture()
        data = json.dumps({"requests": [ITEM] * 4}).encode()
        for _ in range(3):
            b.request("POST", BATCH, data)
        with self.assertRaises(ValueError):
            b.request("POST", BATCH, data)
        self.assertEqual(b.items, 12)

    def test_metadata_required(self):
        b = self.fixture(False)
        with self.assertRaises(ValueError):
            b.request("POST", BATCH, json.dumps({"requests": [ITEM]}).encode())
        self.assertFalse(self.calls)

    def test_timeout_consumes_attempt(self):
        b = self.fixture(False)
        with patch.object(b, "transport", side_effect=TimeoutError()) as send:
            with self.assertRaises(TimeoutError):
                b.request("GET", CHAT, b"")
            with self.assertRaises(ValueError):
                b.request("GET", CHAT, b"")
            self.assertEqual(send.call_count, 1)
        self.assertEqual(json.loads(self.path.read_text()), [1, 0, 0, 0, 0, 1])

    def test_tls_destination_and_errors_filtered(self):
        with patch("gate.http.client.HTTPSConnection") as connection:
            client = connection.return_value
            client.getresponse.return_value.status = 403
            self.assertEqual(gate.upstream(FAKE, "GET", CHAT, b""), (403, b""))
            self.assertEqual(connection.call_args.args[0], "generativelanguage.googleapis.com")
            self.assertEqual(client.request.call_count, 1)
            client.getresponse.return_value.read.assert_not_called()


if __name__ == "__main__":
    unittest.main()
