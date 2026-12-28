"""Check the embedded Python without running any jobs or contacting GitHub."""

import json
import shlex
import unittest
from pathlib import Path


def embedded_python(step):
    source = (
        Path(__file__).resolve().parents[1] / ".smithers/workflows/gardening.ts"
    )
    workflow = source.read_text(encoding="utf-8")
    block = workflow.split(f'name: "{step}"', 1)[1].split("run: [", 1)[1]
    lines = block.split('].join("\\n")', 1)[0].strip().splitlines()
    command = "\n".join(json.loads(line.strip().rstrip(",")) for line in lines)
    args = shlex.split(command)
    if args[-4:-1] != ["python3", "-B", "-c"]:
        raise ValueError(f"Unexpected command in step {step}")
    return args[-1]


class GardeningTest(unittest.TestCase):
    def test_embedded_python_syntax(self):
        for step in ("verify-readme-urls", "verify-sha256-checksums"):
            with self.subTest(step=step):
                compile(embedded_python(step), step, "exec")

    def test_readme_urls(self):
        step = "verify-readme-urls"
        definitions, _ = embedded_python(step).split("\ntext = open(", 1)
        readme = Path(__file__).resolve().parents[1] / "README.md"
        for optimize in (0, 1):
            namespace = {}
            exec(compile(definitions, step, "exec", optimize=optimize), namespace)
            with self.subTest(optimize=optimize, case="empty"):
                with self.assertRaisesRegex(SystemExit, "No URLs found"):
                    namespace["readme_urls"]("# No links here")
            with self.subTest(optimize=optimize, case="documented links"):
                urls = namespace["readme_urls"](readme.read_text(encoding="utf-8"))
                self.assertIn("https://vibelang.sh", urls)
                self.assertEqual(urls, sorted(set(urls)))
            with self.subTest(optimize=optimize, case="HTTP status policy"):
                accepted = namespace["accepted_status"]
                self.assertEqual([c for c in range(100, 600) if accepted(c)], [200, 302])
                self.assertFalse(accepted("timed out"))

    def test_release_checksum_names(self):
        step = "verify-sha256-checksums"
        definitions, _ = embedded_python(step).split("\ntext = open(", 1)
        names = [
            "vibelang-demo-night-deck.pdf",
            "vibelang-demo-night-deck.pptx",
            "vibelang-demo-night-silent.mp4",
            "vibelang-demo-night-with-sound.mp4",
        ]
        digest = "a" * 64

        def checksum_text(assets):
            return "\n".join(f"{digest}  {name}" for name in assets)

        invalid = {
            "empty": [],
            "missing": names[:-1],
            "duplicate replacement": names[:-1] + names[:1],
            "extra duplicate": names + names[:1],
            "unknown replacement": names[:-1] + ["vibelang-demo-night-other.mp4"],
            "extra arbitrary name": names + ["other.zip"],
        }
        for optimize in (0, 1):
            namespace = {}
            exec(compile(definitions, step, "exec", optimize=optimize), namespace)
            parse = namespace["parse_checksums"]
            readme = Path(__file__).resolve().parents[1] / "README.md"
            self.assertCountEqual(
                [name for _, name in parse(readme.read_text(encoding="utf-8"))], names
            )
            with self.subTest(optimize=optimize, case="valid reordered"):
                self.assertEqual(
                    parse(checksum_text(reversed(names))),
                    [(digest, name) for name in reversed(names)],
                )
            for case, assets in invalid.items():
                with self.subTest(optimize=optimize, case=case):
                    with self.assertRaisesRegex(
                        SystemExit, "Expected exactly one checksum"
                    ):
                        parse(checksum_text(assets))
