"""Exercise both gardening commands offline, including optimized Python."""

import hashlib
import io
import re
import sys
import threading
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import gardening

README = (ROOT / "README.md").read_text(encoding="utf-8")
NAMES = [
    "vibelang-demo-night-deck.pdf",
    "vibelang-demo-night-deck.pptx",
    "vibelang-demo-night-silent.mp4",
    "vibelang-demo-night-with-sound.mp4",
]


class GardeningTest(unittest.TestCase):
    def test_readme_urls(self):
        with self.assertRaisesRegex(SystemExit, "No URLs found"):
            gardening.readme_urls("# No links here")
        urls = gardening.readme_urls(README)
        self.assertIn("https://vibelang.sh", urls)
        self.assertEqual(urls, sorted(set(urls)))
        self.assertEqual(
            [c for c in range(100, 600) if gardening.accepted_status(c)], [200, 302]
        )
        self.assertFalse(gardening.accepted_status("timed out"))

    def test_release_checksum_names(self):
        digest = "a" * 64

        def checksum_text(assets):
            return "\n".join(f"{digest}  {name}" for name in assets)

        invalid = {
            "empty": [],
            "missing": NAMES[:-1],
            "duplicate replacement": NAMES[:-1] + NAMES[:1],
            "extra duplicate": NAMES + NAMES[:1],
            "unknown replacement": NAMES[:-1] + ["vibelang-demo-night-other.mp4"],
            "extra arbitrary name": NAMES + ["other.zip"],
        }
        self.assertCountEqual(
            [name for _, name in gardening.parse_checksums(README)], NAMES
        )
        self.assertEqual(
            gardening.parse_checksums(checksum_text(reversed(NAMES))),
            [(digest, name) for name in reversed(NAMES)],
        )
        for case, assets in invalid.items():
            with self.subTest(case=case):
                with self.assertRaisesRegex(SystemExit, "Expected exactly one checksum"):
                    gardening.parse_checksums(checksum_text(assets))

    def test_release_table_before_download(self):
        rows = [line for line in README.splitlines() if line.startswith("| `")]
        original = "\n".join(rows)
        reordered = README.replace(original, "\n".join(reversed(rows)))
        self.assertEqual(
            gardening.parse_release_table(reordered),
            {name: gardening.BASE + name for name in NAMES},
        )
        silent, narrated = [gardening.BASE + name for name in NAMES[2:]]
        swapped = README.replace(silent, "TEMP").replace(narrated, silent).replace("TEMP", narrated)
        for case, text in {
            "swapped": swapped,
            "missing": README.replace(rows[0], ""),
            "duplicate": README.replace(rows[0], rows[0] + "\n" + rows[0]),
            "invalid size": README.replace("3.06 MiB", "306 KB"),
            "wrong tag": README.replace(silent, silent.replace("12-01", "12-02")),
        }.items():
            with self.subTest(case=case):
                download = Mock()
                with self.assertRaisesRegex(SystemExit, "release"):
                    gardening.verify_assets(text, download)
                download.assert_not_called()

    def test_assets_command(self):
        fixture = re.sub(r"[0-9]+\.[0-9]{2} MiB", "0.00 MiB", README)
        for digest, name in gardening.parse_checksums(README):
            fixture = fixture.replace(digest, hashlib.sha256(name.encode()).hexdigest())
        for bad in (False, True):
            responses = {}

            def response(request, timeout):
                name = request.full_url.removeprefix(gardening.BASE)
                payload = b"bad" if bad and name == NAMES[0] else name.encode()
                responses[name] = io.BytesIO(payload)
                return responses[name]

            output = io.StringIO()
            with patch.object(Path, "read_text", return_value=fixture), \
                    patch("urllib.request.urlopen", response), redirect_stdout(output):
                self.assertEqual(gardening.main(["assets"]), int(bad))
            self.assertCountEqual(responses, NAMES)
            self.assertTrue(all(r.closed for r in responses.values()))
            self.assertEqual(output.getvalue().count("MISMATCH"), int(bad))

    def test_correct_digests_do_not_hide_wrong_sizes(self):
        fixture = re.sub(r"[0-9]+\.[0-9]{2} MiB", "0.00 MiB", README)
        for digest, name in gardening.parse_checksums(README):
            fixture = fixture.replace(digest, hashlib.sha256(b"").hexdigest())
        fixture = fixture.replace("0.00 MiB", "1.00 MiB", 1)
        output = io.StringIO()
        with redirect_stdout(output):
            result = gardening.verify_assets(fixture, lambda *a, **kw: io.BytesIO())
        self.assertEqual(result, 1)
        self.assertIn("listed 1.00 MiB, downloaded 0.00 MiB", output.getvalue())
        self.assertEqual(output.getvalue().count("MISMATCH"), 1)

    def test_links_command(self):
        urls = gardening.readme_urls(README)
        for status in (200, 302, 301, 404):
            responses = {}

            def response(request, timeout):
                body = io.BytesIO()
                responses[request.full_url] = body
                if status != 200:
                    raise urllib.error.HTTPError(request.full_url, status, "", {}, body)
                body.status = status
                return body

            opener = Mock()
            opener.open.side_effect = response
            with patch("urllib.request.build_opener", return_value=opener) as build, \
                    patch.object(Path, "read_text", return_value=README), \
                    redirect_stdout(io.StringIO()) as output:
                self.assertEqual(gardening.main(["links"]), int(status not in (200, 302)))
            build.assert_called_once_with(gardening.NoRedirect)
            self.assertEqual(output.getvalue().splitlines(), [f"{status} {u}" for u in urls])
            self.assertTrue(all(c.args[0].get_method() == "HEAD" for c in opener.open.call_args_list))
            self.assertTrue(all(r.closed for r in responses.values()))

    def test_delayed_success_in_three_waves(self):
        elapsed = 0

        def advance():
            nonlocal elapsed
            elapsed += 15

        wave = threading.Barrier(3, action=advance, timeout=2)

        def response(request, timeout):
            wave.wait()
            result = io.BytesIO()
            result.status = 200
            return result

        opener = Mock()
        opener.open.side_effect = response
        urls = [f"https://example.org/{i}" for i in range(9)]
        with redirect_stdout(io.StringIO()):
            status = gardening.verify_links("\n".join(urls), opener, lambda: elapsed)
        self.assertEqual(status, 0)
        self.assertEqual(elapsed, 45)

    def test_shared_deadline_limits_requests_and_reports_unfinished_urls(self):
        elapsed = 0
        timeouts = []

        def response(request, timeout):
            nonlocal elapsed
            timeouts.append(timeout)
            elapsed += 16
            result = io.BytesIO()
            result.status = 200
            return result

        opener = Mock()
        opener.open.side_effect = response
        urls = [f"https://example.org/{i}" for i in range(9)]
        with patch.object(gardening, "WORKERS", 1), redirect_stdout(io.StringIO()) as output:
            status = gardening.verify_links("\n".join(urls), opener, lambda: elapsed)
        self.assertEqual(status, 1)
        self.assertEqual(timeouts, [20] * 6 + [4])
        self.assertEqual(output.getvalue().splitlines(),
                         [f"200 {u}" for u in urls[:6]] + [f"TIMEOUT {u}" for u in urls[6:]])
