"""Time the release integrity step with in-memory responses and no network."""

import hashlib
import io
import json
import statistics
import time
import tracemalloc
from contextlib import redirect_stdout
from unittest.mock import patch

from test_gardening import embedded_python


def main():
    step = "verify-sha256-checksums"
    code = compile(embedded_python(step), step, "exec")
    # Approximate the four release sizes with different deterministic payloads.
    assets = {
        "vibelang-demo-night-deck.pdf": b"A" * 3_210_000,
        "vibelang-demo-night-deck.pptx": b"B" * 2_460_000,
        "vibelang-demo-night-silent.mp4": b"C" * 3_050_000,
        "vibelang-demo-night-with-sound.mp4": b"D" * 7_340_000,
    }
    digests = {name: hashlib.sha256(data).hexdigest() for name, data in assets.items()}
    manifest = "\n".join(f"{digest}  {name}" for name, digest in digests.items())
    expected = [f"OK {name} {digest}" for name, digest in digests.items()]

    def response(request, timeout):
        return io.BytesIO(assets[request.full_url.rsplit("/", 1)[-1]])

    def run(text, status, lines):
        output = io.StringIO()
        namespace = {"open": lambda path, encoding: io.StringIO(text)}
        with redirect_stdout(output):
            start = time.perf_counter_ns()
            try:
                exec(code, namespace)
            except SystemExit as exit_status:
                elapsed = time.perf_counter_ns() - start
                if exit_status.code != status:
                    raise RuntimeError(f"Unexpected exit {exit_status.code}")
            else:
                raise RuntimeError("Missing workflow exit status")
        if output.getvalue().splitlines() != lines:
            raise RuntimeError("Unexpected checksum report")
        return elapsed

    with patch("urllib.request.urlopen", response):
        # Require a wrong digest to fail before accepting any timing samples.
        bad = "0" * 64 + manifest[64:]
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
