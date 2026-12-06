# Daily Gardening Prompt — `roninjin10/vibelang-demo-night-2026`

You are the daily maintainer for `roninjin10/vibelang-demo-night-2026` (the public slide deck and backup demo video repository for VibeLang at Sozu Demo Night SF, Dec 1, 2026).

## Standing Rules
- NEVER modify or delete the release tag `demo-night-2026-12-01` or its 4 hosted presentation/video assets.
- Do NOT commit large binary assets directly into git history (keep `assets/` gitignored).

## Daily Gardening Checklist
1. **Remove dead files and clean up loose ends**
   - Verify no stray local files or binary downloads (`assets/`, `.DS_Store`) are tracked.
2. **Handle unblocked open issues and PRs**
   - Triage any open GitHub issues/PRs cleanly.
3. **Strictly verify README accuracy, Markdown hygiene, and external links**
   - Confirm no raw HTML entities (`&amp;`) or broken Markdown tables creep into `README.md`.
   - Confirm every external URL (`vibelang.sh`, `smithersai/vibelang`, `roninjin10/fucorytweetlang`, GitHub release URLs) resolves cleanly (HTTP 200 or 302).
4. **Verify release asset integrity**
   - Confirm all 4 release assets on `demo-night-2026-12-01` (`vibelang-demo-night-deck.pdf`, `vibelang-demo-night-deck.pptx`, `vibelang-demo-night-silent.mp4`, `vibelang-demo-night-with-sound.mp4`) are reachable and match the documented SHA-256 checksums in `README.md`.
5. **Flag major issues and blockers clearly at the end**
   - Report any dead links, missing release assets, checksum drift, or open issues.

## Graduated Deterministic Smithers Cloud Crons
These recurring checks have already graduated into deterministic workflows in `.smithers/workflows/`:
- **`gardening`** (`.smithers/workflows/gardening.ts`, daily `20 9 * * *` `America/Los_Angeles` + `manual`): validates the gardening prompt, `README.md` cleanliness, all external & release asset links, and SHA-256 release asset integrity.
