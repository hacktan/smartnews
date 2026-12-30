"""Offline tests for single-story compilation and duplicate cost prevention."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import duckdb
import httpx
from openai import OpenAI

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
spec = importlib.util.spec_from_file_location(
    "astra", Path(__file__).resolve().parents[1] / "pipeline/04c_astra_story.py"
)
astra = importlib.util.module_from_spec(spec)
spec.loader.exec_module(astra)


class AstraTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = str(Path(directory.name) / "fixture.duckdb")
        with duckdb.connect(self.path) as db:
            db.execute("CREATE SCHEMA gold")
            db.execute("""CREATE TABLE gold.story_matches AS
                SELECT 'abc' AS story_id, '["a","b"]' AS entry_ids""")
            db.execute("""CREATE TABLE gold.news_articles AS
                SELECT id AS entry_id, id AS feed_source, 'https://' || id || '.example' AS link,
                       'Title' AS title, now() AS published_at, repeat(id, 700) AS full_text,
                       true AS has_full_text FROM (VALUES ('a'), ('b')) t(id)""")
            db.execute("""CREATE TABLE gold.compiled_stories (
                story_id VARCHAR PRIMARY KEY, compiled_title VARCHAR, compiled_summary VARCHAR,
                compiled_body VARCHAR, source_count INT, sources_used VARCHAR, key_claims VARCHAR,
                consensus_points VARCHAR, divergence_points VARCHAR, compiled_at TIMESTAMPTZ,
                model_used VARCHAR)""")

    def run_cli(self, *args):
        with patch.dict(os.environ, DB_PATH=self.path), patch.object(sys, "argv", ["astra", "abc", *args]):
            astra.main()

    def test_preview_and_duplicate_domain_make_no_requests(self):
        with patch.object(astra, "OpenAI") as client:
            self.run_cli()
            with duckdb.connect(self.path) as db:
                db.execute("UPDATE gold.news_articles SET link = 'https://a.example/another'")
            with self.assertRaises(ValueError):
                self.run_cli("--confirm-paid")
            client.assert_not_called()

    def test_single_request_and_no_rebilling(self):
        calls = []

        def respond(request):
            payload = json.loads(request.content)
            calls.append(payload["model"])
            self.assertFalse(payload["store"])
            self.assertEqual(payload["max_output_tokens"], 4096)
            self.assertEqual(payload["text"]["format"]["type"], "json_schema")
            result = dict(compiled_title="Story", compiled_summary="Summary",
                          compiled_body="Sample sentence. " * 60, key_claims=[],
                          consensus_points=[], divergence_points=[])
            return httpx.Response(200, json=dict(
                id="resp_fixture", object="response", status="completed", model=payload["model"],
                output=[dict(id="msg_fixture", type="message", role="assistant", status="completed",
                             content=[dict(type="output_text", text=json.dumps(result), annotations=[])])],
            ))

        with OpenAI(api_key="mock", http_client=httpx.Client(transport=httpx.MockTransport(respond))) as client:
            with patch.object(astra, "OpenAI", return_value=client):
                self.run_cli("--confirm-paid")
                with self.assertRaises(SystemExit), patch("sys.stderr"):
                    self.run_cli("--confirm-paid")
        self.assertEqual(calls, ["gpt-6.3-astra"])
        with duckdb.connect(self.path) as db:
            self.assertEqual(db.execute("SELECT model_used FROM gold.compiled_stories").fetchall(),
                             [("gpt-6.3-astra",)])


if __name__ == "__main__":
    unittest.main()
