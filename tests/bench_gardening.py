"""Time the release integrity step with in-memory responses and no network."""

import hashlib
import io
import json
import statistics
import sys
import time
import tracemalloc
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import gardening


def main():
    # Approximate the four release sizes with different deterministic payloads.
    assets = {
        "vibelang-demo-night-deck.pdf": b"A" * 3_210_000,
        "vibelang-demo-night-deck.pptx": b"B" * 2_460_000,
        "vibelang-demo-night-silent.mp4": b"C" * 3_050_000,
        "vibelang-demo-night-with-sound.mp4": b"D" * 7_340_000,
    }
    digests = {name: hashlib.sha256(data).hexdigest() for name, data in assets.items()}
    manifest = (ROOT / "README.md").read_text(encoding="utf-8")
    expected = []
    for digest, name in gardening.parse_checksums(manifest):
        manifest = manifest.replace(digest, digests[name])
        expected.append(f"OK {name} {digests[name]}")

    def response(request, timeout):
        return io.BytesIO(assets[request.full_url.rsplit("/", 1)[-1]])

    def run(text, status, lines):
        output = io.StringIO()
        with redirect_stdout(output):
            start = time.perf_counter_ns()
            result = gardening.verify_assets(text, response)
            elapsed = time.perf_counter_ns() - start
        if result != status:
            raise RuntimeError(f"Unexpected exit {result}")
        if output.getvalue().splitlines() != lines:
            raise RuntimeError("Unexpected checksum report")
        return elapsed

    # Require a wrong digest to fail before accepting any timing samples.
    bad = manifest.replace(expected[0].split()[-1], "0" * 64)
    run(bad, 1, [expected[0].replace("OK", "MISMATCH"), *expected[1:]])
    for _ in range(2):
        run(manifest, 0, expected)
    samples = [run(manifest, 0, expected) for _ in range(9)]
    tracemalloc.start()
    run(manifest, 0, expected)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(json.dumps({
        "bytes": sum(map(len, assets.values())),
        "median_ns": statistics.median(samples),
        "samples_ns": samples,
        "peak_traced_bytes": peak,
    }))


if __name__ == "__main__":
    main()
