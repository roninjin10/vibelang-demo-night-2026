import { Flow } from "@smthrs/flow"
import { Node } from "@smthrs/plan"
import { CiJob } from "@smthrs/sandbox"
import { Schema } from "effect"

const promptCheck = CiJob.make("gardening-prompt", {
  steps: [
    {
      name: "verify-prompt",
      run: "test -s .smithers/prompts/gardening.md && head -n 5 .smithers/prompts/gardening.md",
    },
  ],
})

const readmeAndLinks = CiJob.make("readme-and-links", {
  steps: [
    {
      name: "readme-markdown-hygiene",
      run: "test -s README.md && ! grep -q '&amp;' README.md",
    },
    {
      name: "verify-readme-urls",
      run: "python3 -B scripts/gardening.py links",
      timeoutSeconds: 120,
    },
  ],
})

const releaseAssets = CiJob.make("release-asset-integrity", {
  steps: [
    {
      name: "verify-sha256-checksums",
      run: "python3 -B scripts/gardening.py assets",
      timeoutSeconds: 300,
    },
  ],
})

export default Flow.make("gardening", {
  description: "Daily vibelang-demo-night-2026 gardening: verifies README links, Markdown cleanliness, and SHA-256 integrity of all 4 release assets.",
  capabilities: ["sandbox:job"],
  modelInvocable: true,
  payload: {
    run: Schema.String,
    repo: Schema.String,
    sha: Schema.String,
    ref: Schema.String,
    event: Schema.String,
  },
  success: Schema.Struct({
    promptCheck: CiJob.Result,
    readmeAndLinks: CiJob.Result,
    releaseAssets: CiJob.Result,
  }),
  body: (run) =>
    Node.all({
      promptCheck: promptCheck.call(run),
      readmeAndLinks: readmeAndLinks.call(run),
      releaseAssets: releaseAssets.call(run),
    }),
})
