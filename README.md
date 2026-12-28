# vibelang-demo-night-2026

Slide deck and backup demo video for the **VibeLang** presentation at **Sozu Demo Night SF** (December 1, 2026).

Large presentation binaries are hosted on the [GitHub Release (`demo-night-2026-12-01`)](https://github.com/roninjin10/vibelang-demo-night-2026/releases/tag/demo-night-2026-12-01) rather than committed directly to git history.

## Release Assets

| Asset | Description | Size | Download |
| --- | --- | --- | --- |
| `vibelang-demo-night-deck.pdf` | Slide deck (PDF) | 3.06 MiB | [Download PDF](https://github.com/roninjin10/vibelang-demo-night-2026/releases/download/demo-night-2026-12-01/vibelang-demo-night-deck.pdf) |
| `vibelang-demo-night-deck.pptx` | Slide deck (editable PowerPoint) | 2.35 MiB | [Download PPTX](https://github.com/roninjin10/vibelang-demo-night-2026/releases/download/demo-night-2026-12-01/vibelang-demo-night-deck.pptx) |
| `vibelang-demo-night-with-sound.mp4` | 3:07 backup demo video (with audio) | 7.00 MiB | [Download MP4 (with sound)](https://github.com/roninjin10/vibelang-demo-night-2026/releases/download/demo-night-2026-12-01/vibelang-demo-night-with-sound.mp4) |
| `vibelang-demo-night-silent.mp4` | 3:07 backup demo video (silent, for live voiceover) | 2.91 MiB | [Download MP4 (silent)](https://github.com/roninjin10/vibelang-demo-night-2026/releases/download/demo-night-2026-12-01/vibelang-demo-night-silent.mp4) |

## Downloading Locally

Using the [GitHub CLI](https://cli.github.com/):

```sh
gh release download demo-night-2026-12-01 -R roninjin10/vibelang-demo-night-2026 --dir ./assets
```

### Viewing & Checksums

- **Slides:** Open `vibelang-demo-night-deck.pdf` in Preview / any PDF viewer, or open `vibelang-demo-night-deck.pptx` in Keynote, PowerPoint, or Google Slides.
- **Backup demo video:** Play `vibelang-demo-night-with-sound.mp4` for the narrated walkthrough, or `vibelang-demo-night-silent.mp4` for live narration.
- **Verify integrity (SHA-256):**

```sh
shasum -a 256 ./assets/*
```

Expected digests for release `demo-night-2026-12-01`:

```text
d0a706cf30683ad7fcc379967d0e98cce33e3b50b5b85be3fa0b1bdefb88b4f1  vibelang-demo-night-deck.pdf
d7b07f4144eb6320a7761ff86b5d04bdc2b7f0fa87b2c7efdc25c8cf4159dccf  vibelang-demo-night-deck.pptx
a9e5230f06cc74df501105288db71c113b225c3d3a4e5fc2004ea515cf9f9c07  vibelang-demo-night-silent.mp4
43da0a2f85920e1dfa63d0c1cbc8717f8e2baec590abbec7b40aa764ec1b1847  vibelang-demo-night-with-sound.mp4
```

## Related Links

- **VibeLang Documentation:** [vibelang.sh](https://vibelang.sh)
- **VibeLang Repository:** [smithersai/vibelang](https://github.com/smithersai/vibelang)
- **Live DSL Example:** [roninjin10/fucorytweetlang](https://github.com/roninjin10/fucorytweetlang)

## Release checks

The daily workflow runs two Python 3.9+ commands from the repository root.
Both check that each filename in the table has exactly one download link to
the pinned release. A swapped or missing link fails before any requests.

- `python3 -B scripts/gardening.py links` checks README URLs with up to three
  concurrent HEAD requests. Only HTTP 200 and 302 pass. The shared deadline
  is 100 seconds, leaving 20 seconds to report unfinished URLs as `TIMEOUT`.
- `python3 -B scripts/gardening.py assets` streams the four linked downloads
  and prints `OK` or `MISMATCH` for each SHA-256 digest.

Both commands use the network. A failed check exits with a nonzero status.
For a mismatch, compare the documented filename, release URL and digest
against the original release before changing the README.

## Offline integrity benchmark

From the repository root with Python 3.9 or newer, run

```sh
python3 -B -m unittest discover -s tests
python3 -B -O -m unittest discover -s tests
python3 -B tests/bench_gardening.py
```

The benchmark executes the release integrity step with an in-memory manifest
and four synthetic responses sized like the release assets. It checks a
mismatched digest and every successful report. The JSON shows nine timings in
nanoseconds after two warmups, their median and peak Python allocations from
a separate pass. Fixture setup, compilation and network time are excluded.
The release assets are neither downloaded nor verified by this command.
