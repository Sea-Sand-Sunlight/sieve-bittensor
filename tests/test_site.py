import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_site", ROOT / "scripts" / "build_site.py")
build_site = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_site)


class SiteTests(unittest.TestCase):
    def test_sample_round_is_v3_and_skips_pool(self):
        sample = build_site.sample_v3_round()
        self.assertEqual(sample["n"], 64)
        self.assertEqual(len(sample["records"]), 64)
        self.assertGreater(sample["score"], 0.0)
        blob = json.dumps(sample)
        self.assertNotIn("hardpool", blob)
        self.assertNotIn("wiki-qwen", blob)

    def test_build_writes_index_without_pool_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            with mock.patch.object(build_site, "SITE", site):
                build_site.main()
            html = (site / "index.html").read_text()
            data = json.loads((site / "sample_round.json").read_text())
            self.assertIn("Weights by epoch", html)
            self.assertIn("This page never prints pool records", html)
            self.assertEqual(data["n"], 64)
            self.assertNotIn("hardpool", html)
            self.assertNotIn(".sieve", html)


if __name__ == "__main__":
    unittest.main()
