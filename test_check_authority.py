"""Tests for check_authority.py. Run: python3 -m unittest -v"""

import csv
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

import check_authority as ca


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_urlopen(captured):
    def _open(req, timeout=None):
        captured.append(req)
        url = req.full_url
        if "/authority?" in url:
            domains = url.split("domains=")[1].split("&")[0].replace("%2C", ",").split(",")
            body = {"data": {"count": len(domains), "results": [
                {"domain": d, "known": d != "unknown-site.dev", "domain_authority": 88.5 if d != "unknown-site.dev" else 0.0,
                 "global_rank": 42 if d != "unknown-site.dev" else None, "referring_domains": 1000}
                for d in domains]}}
        elif "/backlinks?" in url:
            body = {"data": {"target": "stripe.com", "referring_domains": [{"domain": "github.com", "domain_authority": 97.1}]}}
        elif "/anchors?" in url:
            body = {"data": {"target": "stripe.com", "anchors": [{"text": "Stripe", "referring_domains": 5120}]}}
        elif "/site-intel?" in url:
            body = {"data": {"domain": "stripe.com", "server_platform": "cloudflare"}}
        else:
            raise AssertionError(url)
        return FakeResponse(json.dumps(body).encode())
    return _open


class CleanDomain(unittest.TestCase):
    def test_strips_scheme_www_path(self):
        self.assertEqual(ca.clean_domain("https://www.Stripe.com/pricing?x=1"), "stripe.com")
        self.assertEqual(ca.clean_domain("notion.so"), "notion.so")

    def test_rejects_junk(self):
        for bad in ("", "not a domain", "localhost", "-bad-.com"):
            with self.assertRaises(ca.CheckerError):
                ca.clean_domain(bad)


class Offline(unittest.TestCase):
    def test_sample_has_500_top_domains(self):
        sample = ca.load_sample()
        self.assertEqual(len(sample), 500)
        self.assertEqual(sample["facebook.com"]["global_rank"], 1)
        self.assertEqual(sample["facebook.com"]["domain_authority"], 100.0)

    def test_offline_lookup_known_and_unknown(self):
        rows = ca.offline_authority(["github.com", "unknown-site.dev"])
        self.assertTrue(rows[0]["known"])
        self.assertGreater(rows[0]["domain_authority"], 50)
        self.assertFalse(rows[1]["known"])
        self.assertIsNone(rows[1]["domain_authority"])

    def test_offline_cli_needs_no_key(self):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {}, clear=True), redirect_stdout(out), \
                mock.patch("urllib.request.urlopen", side_effect=AssertionError("network")):
            code = ca.main(["authority", "facebook.com", "--offline-sample"])
        self.assertEqual(code, 0)
        self.assertIn("facebook.com", out.getvalue())
        self.assertIn("100.0", out.getvalue())


class Bulk(unittest.TestCase):
    def _csv(self, tmp, rows):
        path = os.path.join(tmp, "in.csv")
        with open(path, "w", newline="") as f:
            csv.writer(f).writerows(rows)
        return path

    def test_reads_domain_column_and_dedupes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._csv(tmp, [["name", "website"], ["A", "https://www.github.com/x"], ["B", "github.com"], ["C", "wikipedia.org"]])
            self.assertEqual(ca.read_domains_csv(path), ["github.com", "wikipedia.org"])

    def test_headerless_first_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._csv(tmp, [["github.com"], ["wikipedia.org"]])
            self.assertEqual(ca.read_domains_csv(path), ["github.com", "wikipedia.org"])

    def test_offline_bulk_writes_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = self._csv(tmp, [["domain"], ["github.com"], ["unknown-site.dev"]])
            out = os.path.join(tmp, "report.csv")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(ca.main(["bulk", "--csv", src, "--out", out, "--offline-sample"]), 0)
            with open(out) as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(list(rows[0].keys()), ca.REPORT_FIELDS)
            self.assertEqual(rows[0]["known"], "True")
            self.assertEqual(rows[1]["known"], "False")
            self.assertEqual(rows[1]["domain_authority"], "")

    def test_live_bulk_batches_by_100(self):
        captured = []
        domains = [f"site{i}.com" for i in range(250)]
        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen(captured)):
            rows = ca.live_authority(domains, "sk_test")
        self.assertEqual(len(captured), 3)
        self.assertEqual(len(rows), 250)
        self.assertTrue(all(r["source"] == "live" for r in rows))


class Badge(unittest.TestCase):
    def test_markdown(self):
        s = ca.badge_snippet("https://www.stripe.com", "markdown")
        self.assertEqual(s, "[![SpecStream DA](https://api.specstream.ai/v1/badge/authority?domain=stripe.com)]"
                            "(https://specstream.ai/tools/backlink-checker?domain=stripe.com)")

    def test_html_and_style(self):
        s = ca.badge_snippet("stripe.com", "html", "for-the-badge")
        self.assertIn('<img src="https://api.specstream.ai/v1/badge/authority?domain=stripe.com&style=for-the-badge"', s)
        self.assertIn('alt="SpecStream DA"', s)

    def test_rst_and_url(self):
        self.assertTrue(ca.badge_snippet("stripe.com", "rst").startswith(".. image:: https://api.specstream.ai"))
        self.assertEqual(ca.badge_snippet("stripe.com", "url"), "https://api.specstream.ai/v1/badge/authority?domain=stripe.com")

    def test_badge_rejects_bad_domain(self):
        with self.assertRaises(ca.CheckerError):
            ca.badge_snippet("<script>", "markdown")


class LiveApi(unittest.TestCase):
    def test_authority_contract(self):
        captured = []
        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen(captured)):
            rows = ca.live_authority(["stripe.com", "notion.so"], "sk_test")
        req = captured[0]
        self.assertEqual(req.full_url, "https://api.specstream.ai/v1/authority?domains=stripe.com%2Cnotion.so")
        self.assertEqual(req.get_header("Authorization"), "Bearer sk_test")
        self.assertEqual([r["domain_authority"] for r in rows], [88.5, 88.5])

    def test_backlinks_and_anchors_use_target(self):
        captured = []
        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen(captured)):
            bl = ca.backlinks("stripe.com", "k", limit=20)
            an = ca.anchors("stripe.com", "k", limit=10)
        self.assertIn("/v1/backlinks?target=stripe.com&limit=20", captured[0].full_url)
        self.assertIn("/v1/anchors?target=stripe.com&limit=10", captured[1].full_url)
        self.assertEqual(bl["referring_domains"][0]["domain"], "github.com")
        self.assertEqual(an["anchors"][0]["text"], "Stripe")

    def test_site_intel_uses_domain(self):
        captured = []
        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen(captured)):
            si = ca.site_intel("stripe.com", "k")
        self.assertIn("/v1/site-intel?domain=stripe.com", captured[0].full_url)
        self.assertEqual(si["server_platform"], "cloudflare")

    def test_missing_key_points_to_signup_and_offline(self):
        with self.assertRaises(ca.CheckerError) as e:
            ca.live_authority(["stripe.com"], None)
        self.assertIn("specstream.ai/workspace", str(e.exception))
        self.assertIn("--offline-sample", str(e.exception))

    def test_http_402_message(self):
        err = ca.urllib.error.HTTPError("u", 402, "Payment Required", {}, io.BytesIO(b"{}"))
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(ca.CheckerError) as e:
                ca.site_intel("stripe.com", "k")
        self.assertIn("402", str(e.exception))

    def test_cli_exit_code_on_error(self):
        with mock.patch.dict(os.environ, {}, clear=True), redirect_stdout(io.StringIO()), \
                mock.patch("sys.stderr", new=io.StringIO()):
            self.assertEqual(ca.main(["authority", "stripe.com", "--api-key", ""]), 1)


if __name__ == "__main__":
    unittest.main()
