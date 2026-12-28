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
      run: [
        "PYTHONDONTWRITEBYTECODE=1 python3 -B -c '",
        "import re, sys, urllib.request, urllib.error;",
        "def readme_urls(text):",
        "  urls = sorted(set(re.findall(r\"https://[^\\s)<>\\\"\\x27]+\", text)))",
        "  if not urls:",
        "    raise SystemExit(\"No URLs found in README.md\")",
        "  return urls",
        "def accepted_status(code):",
        "  return code in (200, 302)",
        "text = open(\"README.md\", encoding=\"utf-8\").read();",
        "urls = readme_urls(text)",
        "class NoRedirect(urllib.request.HTTPRedirectHandler):",
        "  def redirect_request(self, req, fp, code, msg, headers, newurl): return None;",
        "opener = urllib.request.build_opener(NoRedirect);",
        "bad = [];",
        "for u in urls:",
        "  req = urllib.request.Request(u, method=\"HEAD\", headers={\"User-Agent\": \"smithers-gardening/1.0\"});",
        "  try:",
        "    resp = opener.open(req, timeout=20);",
        "    code = resp.status;",
        "  except urllib.error.HTTPError as e:",
        "    code = e.code;",
        "  except Exception as e:",
        "    code = str(e);",
        "  print(f\"{code} {u}\");",
        "  if not accepted_status(code):",
        "    bad.append((u, code));",
        "sys.exit(1 if bad else 0)'",
      ].join("\n"),
      timeoutSeconds: 120,
    },
  ],
})

const releaseAssets = CiJob.make("release-asset-integrity", {
  steps: [
    {
      name: "verify-sha256-checksums",
      run: [
        "PYTHONDONTWRITEBYTECODE=1 python3 -B -c '",
        "import hashlib, re, sys, urllib.request;",
        "def parse_checksums(text):",
        "  required = {",
        "    \"vibelang-demo-night-deck.pdf\",",
        "    \"vibelang-demo-night-deck.pptx\",",
        "    \"vibelang-demo-night-silent.mp4\",",
        "    \"vibelang-demo-night-with-sound.mp4\",",
        "  }",
        "  pairs = re.findall(r\"^([0-9a-f]{64})[ \\t]+(.+)$\", text, re.M)",
        "  if len(pairs) != len(required) or {name for _, name in pairs} != required:",
        "    raise SystemExit(\"Expected exactly one checksum per release asset in README.md\")",
        "  return pairs",
        "text = open(\"README.md\", encoding=\"utf-8\").read();",
        "pairs = parse_checksums(text)",
        "base = \"https://github.com/roninjin10/vibelang-demo-night-2026/releases/download/demo-night-2026-12-01/\";",
        "bad = [];",
        "for expected, name in pairs:",
        "  h = hashlib.sha256();",
        "  req = urllib.request.Request(base + name, headers={\"User-Agent\": \"smithers-gardening/1.0\"});",
        "  with urllib.request.urlopen(req, timeout=60) as r:",
        "    while True:",
        "      chunk = r.read(65536);",
        "      if not chunk: break;",
        "      h.update(chunk);",
        "  actual = h.hexdigest();",
        "  ok = actual == expected;",
        "  print(\"OK\" if ok else \"MISMATCH\", name, actual);",
        "  if not ok: bad.append((name, expected, actual));",
        "sys.exit(1 if bad else 0)'",
      ].join("\n"),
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
