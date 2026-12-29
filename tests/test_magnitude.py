"""Test the experimental adapter with a controlled loopback HTTP service.

No real model weights or network downloads are used by these tests.
"""
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from bioai import core, magnitude
from bioai.app import make_app

MODEL = "hf:Example/Qwen3.5-4B-GGUF/model-Q4.gguf"
PID = magnitude.profile_id(MODEL)


class HybridTests(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.model_metadata = {}
        self.response = {"choices": [{"message": {"content": "50%"}, "finish_reason": "stop"}],
                         "usage": {"completion_tokens": 2}}
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                owner.requests.append((self.path, None))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                data = {"data": [{"id": MODEL, **owner.model_metadata}, {"id": "cloud:gpt"},
                                 {"id": "hf:Example/Cloud/model.gguf", "hosted": True},
                                 {"id": "https://example.com/model.gguf"}]}
                self.wfile.write(json.dumps(data).encode())

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                owner.requests.append((self.path, body))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(owner.response).encode())

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.thread.join, 0.1)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.client = TestClient(make_app(Path(self.tmp.name) / "test.sqlite"),
                                 headers={"X-BioAI-Local": "1"})
        self.addCleanup(self.client.close)
        self.env = patch.dict(os.environ, {"BIOAI_ENABLE_MAGNITUDE": "1"})
        self.env.start(); self.addCleanup(self.env.stop)
        self.base = patch.object(magnitude, "BASE", f"http://127.0.0.1:{self.server.server_port}/inference/v1")
        self.base.start(); self.addCleanup(self.base.stop)

    def test_discovery_and_cloud_rejection(self):
        with patch.object(core, "installed_models", return_value={"qwen3:4b": {"size": 12}}):
            status = self.client.get("/api/status").json()
        self.assertEqual(status["engines"], {"ollama": "reachable", "magnitude": "reachable"})
        self.assertEqual([m["id"] for m in status["catalog"] if m["engine"] == "magnitude"], [PID])
        self.assertTrue(any(m["id"] == "lite" and m["installed"] for m in status["catalog"]))

    def test_chat_and_gc_check(self):
        result = self.client.post("/api/chat", json={"profile": PID, "prompt": "GC content of ATGCGCGTAA."})
        self.assertEqual(result.status_code, 200, result.text)
        data = result.json()
        self.assertEqual(data["engine"], "magnitude")
        self.assertEqual(data["computed_agreement"], "matches")
        self.assertEqual(data["tokens"], 2)
        self.assertIsNone(data["tokens_per_s"])
        self.assertGreaterEqual(data["wall_tokens_per_s"], 0)
        path, payload = self.requests[-1]
        self.assertEqual(path, "/inference/v1/chat/completions")
        self.assertEqual(payload["model"], MODEL)
        self.assertEqual(payload["max_tokens"], 1536)
        self.assertNotIn("tools", payload)

    def test_runtime_advertised_limits_and_schema(self):
        self.model_metadata.update({
            "name": "LFM3 1.7B Q4", "context_length": 4096,
            "top_provider": {"max_completion_tokens": 1024},
            "supported_parameters": ["response_format", "structured_outputs", "reasoning_effort"],
            "reasoning": {"supported_efforts": ["none", "high"], "mandatory": False},
        })
        result = self.client.post("/api/chat", json={"profile": PID, "prompt": "short test"})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["output_limit"], 1024)
        self.assertEqual(self.requests[-1][1]["max_tokens"], 1024)
        self.assertNotIn("reasoning_effort", self.requests[-1][1])
        self.response["choices"][0]["message"]["content"] = json.dumps({"code":"print(42)","notes":"synthetic"})
        result = self.client.post("/api/code", json={"profile": PID, "prompt":"Write a Python script"})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(self.requests[-1][1]["response_format"]["json_schema"]["schema"],core.CODE_SCHEMA)
        self.assertEqual(self.requests[-1][1]["max_tokens"],1024)
        self.assertEqual(self.requests[-1][1]["reasoning_effort"],"none")

    def test_tool_call_not_displayed_or_executed(self):
        self.response["choices"][0]["message"]["content"] = "<tool_call>fake</tool_call>"
        r=self.client.post("/api/chat",json={"profile":PID,"prompt":"GC content"})
        self.assertEqual(r.status_code,400)
        self.assertIn("never executes",r.json()["detail"])

    def test_code_validation(self):
        self.response["choices"][0]["message"]["content"] = json.dumps({"code": "print(42)", "notes": "synthetic"})
        result = self.client.post("/api/code", json={"profile": PID, "prompt": "Write a Python script"})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["syntax"], "Python syntax passed")
        self.assertEqual(result.json()["engine"], "magnitude")

    def test_rag(self):
        self.client.app.state.store.ingest("synthetic.txt", b"BRCA1 supports DNA repair.")
        self.response["choices"][0]["message"]["content"] = "DNA repair [S1]"
        result = self.client.post("/api/rag", json={"profile": PID, "prompt": "DNA repair"})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["sources"][0]["source"], "synthetic.txt")
        self.assertEqual(result.json()["engine"], "magnitude")

    def test_unknown_and_disabled_fail_closed(self):
        unknown = "mag-" + "f" * 24
        r = self.client.post("/api/chat", json={"profile": unknown, "prompt": "test"})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(any(body for _, body in self.requests))
        with patch.dict(os.environ, {"BIOAI_ENABLE_MAGNITUDE": "0"}):
            self.requests.clear()
            r = self.client.post("/api/chat", json={"profile": PID, "prompt": "test"})
            self.assertEqual(r.status_code, 400)
            self.assertFalse(self.requests)

    def test_truncated_and_missing_usage(self):
        self.response.pop("usage")
        self.response["choices"][0]["finish_reason"] = "length"
        result = self.client.post("/api/chat", json={"profile": PID, "prompt": "test"}).json()
        self.assertTrue(result["truncated"])
        self.assertIsNone(result["tokens"])
        self.assertIsNone(result["wall_tokens_per_s"])

    def test_backend_failure_does_not_fall_back(self):
        with patch.object(magnitude, "BASE", "http://127.0.0.1:1/inference/v1"), patch.object(core, "installed_models", return_value={}):
            status = self.client.get("/api/status").json()
            self.assertEqual(status["engines"]["magnitude"], "unreachable")
            r = self.client.post("/api/chat", json={"profile": PID, "prompt": "test"})
        self.assertEqual(r.status_code, 503)
        self.assertFalse(self.requests)
