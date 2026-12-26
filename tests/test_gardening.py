"""Parse the embedded Python without running any jobs or contacting GitHub."""

import json
import shlex
import unittest
from pathlib import Path


class GardeningTest(unittest.TestCase):
    def test_embedded_python_syntax(self):
        source = Path(__file__).resolve().parents[1] / ".smithers/workflows/gardening.ts"
        workflow = source.read_text(encoding="utf-8")
        for step in ("verify-readme-urls", "verify-sha256-checksums"):
            with self.subTest(step=step):
                block = workflow.split(f'name: "{step}"', 1)[1].split("run: [", 1)[1]
                lines = block.split('].join("\\n")', 1)[0].strip().splitlines()
                command = "\n".join(json.loads(line.strip().rstrip(",")) for line in lines)
                args = shlex.split(command)
                self.assertEqual(args[-4:-1], ["python3", "-B", "-c"])
                compile(args[-1], step, "exec")
