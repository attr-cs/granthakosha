#!/usr/bin/env python3
"""End-to-end tests for the Granthakosha agent access layer.

Run:
  python agent/tests/test_agent.py                 # fixture + real export/DB when present
  python agent/tests/test_agent.py --fixture-only  # fixture only (fast, no real data needed)
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent.parent
ROOT = AGENT_DIR.parent
sys.path.insert(0, str(AGENT_DIR / "client"))
sys.path.insert(0, str(AGENT_DIR / "api"))
sys.path.insert(0, str(AGENT_DIR / "mcp"))

from granthakosha import Granthakosha, NotFound  # noqa: E402

FIXTURE_API = AGENT_DIR / "api" / "v1-fixtures"
REAL_API = AGENT_DIR / "api" / "v1"
REAL_DB = ROOT / "catalog" / "granthakosha.db"
REAL_EXPORT = ROOT / "catalog" / "export"
MCP_SERVER = AGENT_DIR / "mcp" / "gk_mcp.py"
CLI = AGENT_DIR / "cli" / "gk.py"
SERVE = AGENT_DIR / "api" / "serve.py"
BUILD = AGENT_DIR / "api" / "build_api.py"

FIXTURE_ONLY = "--fixture-only" in sys.argv
if FIXTURE_ONLY:
    sys.argv.remove("--fixture-only")


def run(cmd, timeout=120):
    env = dict(os.environ, PYTHONUTF8="1")
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=timeout, env=env, cwd=str(ROOT))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class McpClient:
    def __init__(self, args):
        self.proc = subprocess.Popen(
            [sys.executable, str(MCP_SERVER)] + args,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", cwd=str(ROOT),
        )
        self.next_id = 0

    def send(self, obj):
        self.proc.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    def recv(self):
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("MCP server closed: " + self.proc.stderr.read())
        return json.loads(line)

    def request(self, method, params=None):
        self.next_id += 1
        msg = {"jsonrpc": "2.0", "id": self.next_id, "method": method}
        if params is not None:
            msg["params"] = params
        self.send(msg)
        return self.recv()

    def initialize(self):
        r = self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                        "clientInfo": {"name": "test", "version": "1"}})
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return r

    def tool(self, name, args):
        r = self.request("tools/call", {"name": name, "arguments": args})
        res = r["result"]
        data = res.get("structuredContent")
        if data is None:
            data = json.loads(res["content"][0]["text"])
        return res, data

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=10)
        except Exception:
            self.proc.kill()
        for stream in (self.proc.stdout, self.proc.stderr):
            try:
                stream.close()
            except Exception:
                pass


class FixtureApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="gk-fixture-")
        cls.api_dir = Path(cls.tmp) / "v1"
        r = run([sys.executable, str(BUILD), "--source", "fixtures", "--out", str(cls.api_dir), "--quiet"])
        assert r.returncode == 0, r.stderr
        cls.gk = Granthakosha(cls.api_dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_index_and_counts(self):
        idx = self.gk.index()
        self.assertEqual(idx["api_version"], "v1")
        self.assertTrue(idx["fixture"])
        self.assertEqual(idx["counts"]["works"], 9)
        self.assertEqual(idx["counts"]["editions"], 17)
        self.assertEqual(idx["counts"]["passages"], 12)
        self.assertEqual(idx["counts"]["work_topics"], 36)
        for name in ("works.json", "works-index.json", "editions.json", "editions-index.json", "persons.json",
                     "topics.json", "lineage.json", "lineage-index.json", "versions.json", "search-index.json",
                     "passages.jsonl", "categories.json", "stats.json", "index.json"):
            self.assertTrue((self.api_dir / name).is_file(), name)
        self.assertTrue((self.api_dir / "works" / "swapna-shastra.json").is_file())
        self.assertTrue((self.api_dir / "topics" / "dreams.json").is_file())

    def test_search(self):
        res = self.gk.search("dreams")
        self.assertEqual([w["id"] for w in res["results"]["works"]], ["swapna-shastra"])
        self.assertEqual([t["id"] for t in res["results"]["topics"]], ["dreams"])
        self.assertEqual(res["results"]["works"][0]["editions"], 1)
        self.assertEqual(res["results"]["topics"][0]["works_count"], 1)
        res = self.gk.search("rāmāyaṇa")
        self.assertEqual(res["counts"]["works"] + res["counts"]["topics"] + res["counts"]["persons"] + res["counts"]["editions"], 0)
        res = self.gk.search("shankara", type="persons")
        self.assertEqual(res["results"]["persons"][0]["id"], "shankara")
        res = self.gk.search("yogasutra")
        self.assertIn("yoga-sutra", [w["id"] for w in res["results"]["works"]])

    def test_work_detail(self):
        d = self.gk.work("swapna-shastra")
        self.assertEqual(d["work"]["title_en"], "Swapna Shastra")
        self.assertEqual(len(d["editions"]), 2)
        self.assertEqual(d["counts"]["editions"], 1)
        self.assertEqual(d["counts"]["editions_total"], 2)
        self.assertEqual({t["id"] for t in d["topics"]}, {"dreams", "subconsciousness", "divination", "omens"})
        self.assertEqual(d["passages_total"], 1)
        self.assertEqual(d["api_path"], "works/swapna-shastra.json")
        dup = [e for e in d["editions"] if e.get("duplicate_of")]
        self.assertEqual(len(dup), 1)
        low = [e for e in d["editions"] if e.get("quality") == "low_ocr"]
        self.assertEqual(len(low), 1)
        with self.assertRaises(NotFound) as ctx:
            self.gk.work("swapna-shastr")
        self.assertEqual(ctx.exception.suggestions[0]["id"], "swapna-shastra")

    def test_edition_person_topic(self):
        e = self.gk.edition("sd:doc_yoga/yogasuutra")
        self.assertEqual(e["work"]["id"], "yoga-sutra")
        self.assertEqual(e["edition"]["source"], "sanskritdocuments")
        self.assertTrue(e["edition"]["source_url"].startswith("https://sanskritdocuments.org/"))
        p = self.gk.person("shankara")
        self.assertEqual(p["name"], "Adi Shankara")
        self.assertIn("brahma-sutra-bhashya-shankara", [w["id"] for w in p["works"]])
        self.assertEqual([g["id"] for g in p["guru"]], ["govinda-bhagavatpada"])
        self.assertIn("sureshvara", [s["id"] for s in p["shishya"]])
        t = self.gk.topic("dreams")
        self.assertEqual([w["id"] for w in t["works"]], ["swapna-shastra"])
        self.assertTrue(any(r["id"] == "subconsciousness" for r in t["related"]))
        t2 = self.gk.topic("svapna")
        self.assertEqual(t2["topic"]["id"], "dreams")

    def test_lineage(self):
        d = self.gk.lineage("vyasa", depth=2)
        self.assertEqual(d["type"], "person")
        self.assertGreaterEqual(len(d["edges"]), 8)
        rels = {e["relation"] for e in d["edges"]}
        self.assertIn("guru_of", rels)
        self.assertIn("authored_by", rels)
        self.assertTrue(all("from_label" in e and "to_label" in e for e in d["edges"]))
        d2 = self.gk.lineage(relation="commentary_on")
        self.assertEqual(d2["total"], 2)
        self.assertEqual({e["relation"] for e in d2["edges"]}, {"commentary_on"})
        d3 = self.gk.lineage("brahma-sutra", relation="commentary_on")
        self.assertEqual(len(d3["edges"]), 1)
        self.assertEqual(d3["edges"][0]["from_id"], "brahma-sutra-bhashya-shankara")

    def test_search_text_and_passages(self):
        res = self.gk.search_text("yoga")
        self.assertEqual(res["total_matched"], 2)
        self.assertEqual({h["work_id"] for h in res["hits"]}, {"yoga-sutra"})
        self.assertTrue(all(h["source_url"] for h in res["hits"]))
        res = self.gk.search_text("dharma")
        self.assertEqual(res["total_matched"], 1)
        self.assertEqual(res["hits"][0]["work_id"], "bhagavad-gita")
        res = self.gk.search_text("yoga", work_id="yoga-sutra", limit=1)
        self.assertEqual(len(res["hits"]), 1)
        res = self.gk.search_text("rāmāyaṇa")
        self.assertEqual(res["total_matched"], 0)
        ps = self.gk.passages(edition_id="sd:doc_yoga/yogasuutra")
        self.assertEqual(len(ps), 3)
        self.assertEqual(ps[0]["location"], "1.1")

    def test_random_and_category(self):
        p = self.gk.random_passage(topic="dreams", seed=7)
        self.assertEqual(p["work_id"], "swapna-shastra")
        self.assertEqual(p["work"]["id"], "swapna-shastra")
        p2 = self.gk.random_passage(work_id="yoga-sutra", seed=1)
        self.assertEqual(p2["work_id"], "yoga-sutra")
        self.assertEqual(p2["location"], "1.1")
        p3 = self.gk.random_passage(language="sa", seed=3)
        self.assertTrue(p3["lang"] == "sa" or p3["translation_lang"] == "sa")
        with self.assertRaises(NotFound):
            self.gk.random_passage(topic="nonexistent-topic")
        cat = self.gk.list_category("veda")
        self.assertEqual(cat["total"], 1)
        self.assertEqual(cat["works"][0]["id"], "rigveda")
        allcats = self.gk.list_category()
        self.assertEqual(allcats["total_works"], 9)
        self.assertEqual(sum(c["works"] for c in allcats["categories"]), 9)

    def test_cli_fixture(self):
        r = run([sys.executable, str(CLI), "search", "dreams", "--api", str(self.api_dir), "--json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["results"]["works"][0]["id"], "swapna-shastra")
        r = run([sys.executable, str(CLI), "work", "swapna-shastra", "--api", str(self.api_dir), "--json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["work"]["id"], "swapna-shastra")
        r = run([sys.executable, str(CLI), "text", "sd:doc_yoga/yogasuutra", "--api", str(self.api_dir), "--limit", "2", "--json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(json.loads(r.stdout)), 2)
        r = run([sys.executable, str(CLI), "random", "--topic", "dreams", "--seed", "1", "--api", str(self.api_dir), "--json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["work_id"], "swapna-shastra")
        r = run([sys.executable, str(CLI), "topics", "--query", "dream", "--api", str(self.api_dir), "--json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)[0]["id"], "dreams")
        r = run([sys.executable, str(CLI), "lineage", "vyasa", "--api", str(self.api_dir), "--json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreater(len(json.loads(r.stdout)["edges"]), 0)
        r = run([sys.executable, str(CLI), "work", "swapna-shastr", "--api", str(self.api_dir)])
        self.assertEqual(r.returncode, 1)
        self.assertIn("did you mean", r.stderr)
        self.assertIn("swapna-shastra", r.stderr)


class McpFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mcp = McpClient(["--backend", "fixtures"])
        cls.init = cls.mcp.initialize()

    @classmethod
    def tearDownClass(cls):
        cls.mcp.close()

    def test_initialize_and_list(self):
        res = self.init["result"]
        self.assertEqual(res["serverInfo"]["name"], "granthakosha")
        self.assertEqual(res["protocolVersion"], "2025-06-18")
        r = self.mcp.request("tools/list")
        names = [t["name"] for t in r["result"]["tools"]]
        self.assertEqual(names, ["search_catalog", "search_text", "get_work", "get_edition", "get_person",
                                 "get_lineage", "get_topics", "list_category", "random_passage"])
        for t in r["result"]["tools"]:
            self.assertEqual(t["inputSchema"]["type"], "object")

    def test_all_tools(self):
        res, d = self.mcp.tool("search_catalog", {"query": "dreams"})
        self.assertFalse(res.get("isError"))
        self.assertEqual(d["results"]["works"][0]["id"], "swapna-shastra")
        res, d = self.mcp.tool("search_text", {"query": "yoga", "limit": 2})
        self.assertEqual(d["total_matched"], 2)
        self.assertTrue(d["hits"][0]["source_url"])
        res, d = self.mcp.tool("get_work", {"id": "swapna-shastra", "passages_limit": 1})
        self.assertEqual(d["work"]["id"], "swapna-shastra")
        self.assertEqual(len(d["passages"]), 1)
        res, d = self.mcp.tool("get_edition", {"id": "sd:doc_yoga/yogasuutra"})
        self.assertEqual(d["edition"]["id"], "sd:doc_yoga/yogasuutra")
        res, d = self.mcp.tool("get_person", {"id": "shankara"})
        self.assertEqual(d["id"], "shankara")
        res, d = self.mcp.tool("get_lineage", {"id": "vyasa", "depth": 2})
        self.assertGreater(len(d["edges"]), 5)
        res, d = self.mcp.tool("get_lineage", {"relation": "commentary_on"})
        self.assertEqual(d["total"], 2)
        res, d = self.mcp.tool("get_topics", {"id": "dreams"})
        self.assertEqual(d["topic"]["id"], "dreams")
        self.assertEqual(d["works"][0]["id"], "swapna-shastra")
        res, d = self.mcp.tool("get_topics", {"query": "dream"})
        self.assertEqual(d["topics"][0]["id"], "dreams")
        res, d = self.mcp.tool("list_category", {"category": "veda"})
        self.assertEqual(d["works"][0]["id"], "rigveda")
        res, d = self.mcp.tool("list_category", {})
        self.assertEqual(d["total_works"], 9)
        res, d = self.mcp.tool("random_passage", {"topic": "dreams", "seed": 1})
        self.assertEqual(d["work_id"], "swapna-shastra")
        res, d = self.mcp.tool("get_work", {"id": "no-such-work"})
        self.assertTrue(res.get("isError"))
        self.assertIn("suggestions", d)

    def test_protocol_edges(self):
        r = self.mcp.request("ping")
        self.assertEqual(r["result"], {})
        r = self.mcp.request("no/such/method")
        self.assertEqual(r["error"]["code"], -32601)
        r = self.mcp.request("resources/list")
        self.assertEqual(r["result"], {"resources": []})


class HttpServerTests(unittest.TestCase):
    def test_serve_cors_and_http_client(self):
        port = free_port()
        proc = subprocess.Popen([sys.executable, str(SERVE), "--dir", str(FIXTURE_API), "--port", str(port)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=str(ROOT))
        try:
            base = f"http://127.0.0.1:{port}/api/v1"
            for _ in range(50):
                try:
                    with urllib.request.urlopen(base + "/index.json", timeout=2) as r:
                        self.assertEqual(r.status, 200)
                        self.assertEqual(r.headers.get("Access-Control-Allow-Origin"), "*")
                        idx = json.loads(r.read().decode("utf-8"))
                        self.assertEqual(idx["api_version"], "v1")
                        break
                except Exception:
                    time.sleep(0.1)
            else:
                self.fail("server did not start")
            req = urllib.request.Request(base + "/works/swapna-shastra.json", method="OPTIONS")
            with urllib.request.urlopen(req, timeout=5) as r:
                self.assertEqual(r.status, 204)
                self.assertEqual(r.headers.get("Access-Control-Allow-Origin"), "*")
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(base + "/no-such-file.json", timeout=5)
            self.assertEqual(ctx.exception.code, 404)
            ctx.exception.close()
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/../build_api.py", timeout=5)
            self.assertEqual(ctx.exception.code, 403)
            ctx.exception.close()
            gk = Granthakosha(base)
            self.assertEqual(gk.search("dreams")["results"]["works"][0]["id"], "swapna-shastra")
            self.assertEqual(gk.work("swapna-shastra")["work"]["title_en"], "Swapna Shastra")
            self.assertEqual(gk.search_text("yoga")["total_matched"], 2)
            self.assertEqual(gk.random_passage(topic="dreams", seed=1)["work_id"], "swapna-shastra")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
            for stream in (proc.stdout, proc.stderr):
                try:
                    stream.close()
                except Exception:
                    pass


@unittest.skipIf(FIXTURE_ONLY, "fixture-only run")
class RealDataTests(unittest.TestCase):
    def test_real_export_api(self):
        if not (REAL_API / "index.json").exists():
            self.skipTest("agent/api/v1 not built")
        gk = Granthakosha(REAL_API)
        idx = gk.index()
        self.assertEqual(idx["api_version"], "v1")
        self.assertFalse(idx["fixture"])
        self.assertEqual(idx["source"], "export")
        if (REAL_EXPORT / "stats.json").exists():
            stats = json.loads((REAL_EXPORT / "stats.json").read_text(encoding="utf-8"))
            scope = stats.get("export_scope", {})
            for key, api_key in (("works", "works"), ("editions", "editions"), ("persons", "persons"),
                                 ("lineage_edges", "lineage_edges"), ("versions", "versions"),
                                 ("topics", "topics"), ("passages", "passages")):
                if key in scope:
                    self.assertEqual(idx["counts"][api_key], scope[key], key)
        res = gk.search("ramayana", type="works", limit=5)
        self.assertEqual(res["results"]["works"][0]["id"], "ramayana")
        w = gk.work("bhagavad-gita")
        self.assertEqual(w["work"]["title_en"], "Bhagavad Gita")
        self.assertGreater(len(w["editions"]), 0)
        self.assertGreater(len(w["versions"]), 0)
        self.assertGreater(len(w["lineage"]), 0)
        p = gk.random_passage(seed=42)
        self.assertTrue(p["work_id"])
        self.assertTrue(p["source_url"] or p["work"]["id"])
        st = gk.search_text("karma", limit=3)
        self.assertGreater(st["total_matched"], 0)
        self.assertTrue(all(h["source_url"] for h in st["hits"]))
        self.assertGreater(len(gk.topics()), 0)
        self.assertGreater(len(gk.lineage(relation="commentary_on")["edges"]), 0)

    def test_real_db_mcp(self):
        if not REAL_DB.exists():
            self.skipTest("catalog DB not present")
        mcp = McpClient(["--backend", "db"])
        try:
            init = mcp.initialize()
            self.assertEqual(init["result"]["serverInfo"]["name"], "granthakosha")
            res, d = mcp.tool("search_catalog", {"query": "ramayana", "type": "works", "limit": 3})
            self.assertFalse(res.get("isError"))
            self.assertEqual(d["results"]["works"][0]["id"], "ramayana")
            res, d = mcp.tool("get_work", {"id": "bhagavad-gita", "passages_limit": 0})
            self.assertEqual(d["work"]["id"], "bhagavad-gita")
            self.assertGreater(len(d["editions"]), 0)
            res, d = mcp.tool("get_person", {"id": "shankara"})
            self.assertEqual(d["id"], "shankara")
            self.assertGreater(len(d["works"]), 0)
            res, d = mcp.tool("get_lineage", {"id": "vyasa", "depth": 1})
            self.assertGreater(len(d["edges"]), 0)
            res, d = mcp.tool("get_topics", {"query": "yoga", "limit": 5})
            self.assertGreater(len(d["topics"]), 0)
            res, d = mcp.tool("list_category", {"category": "veda", "limit": 3})
            self.assertGreater(d["total"], 0)
            res, d = mcp.tool("random_passage", {"seed": 42})
            self.assertTrue(d.get("work_id"))
            res, d = mcp.tool("search_text", {"query": "karma", "limit": 3})
            self.assertFalse(res.get("isError"))
            self.assertGreater(d["total_matched"], 0)
            self.assertIn(d["index"], ("fts5", "like-prefilter", "scan-fallback"))
        finally:
            mcp.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
