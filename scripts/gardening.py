"""README checks for the daily Smithers workflow."""

import argparse
import hashlib
import queue
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = ("https://github.com/roninjin10/vibelang-demo-night-2026/"
        "releases/download/demo-night-2026-12-01/")
ASSETS = {
    "vibelang-demo-night-deck.pdf",
    "vibelang-demo-night-deck.pptx",
    "vibelang-demo-night-silent.mp4",
    "vibelang-demo-night-with-sound.mp4",
}
HEADERS = {"User-Agent": "smithers-gardening/1.0"}
LINK_BUDGET = 100  # Reserve 20 seconds of the workflow step for reporting.
WORKERS = 3


def parse_checksums(text):
    pairs = re.findall(r"^([0-9a-f]{64})[ \t]+(.+)$", text, re.M)
    if len(pairs) != len(ASSETS) or {name for _, name in pairs} != ASSETS:
        raise SystemExit("Expected exactly one checksum per release asset in README.md")
    return pairs


def parse_release_rows(text):
    section = re.search(r"^## Release Assets[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not section:
        raise SystemExit("Missing Release Assets section in README.md")
    rows = section[1].strip().splitlines()
    if len(rows) < 2 or not re.fullmatch(r"\|(?:\s*:?-{3,}:?\s*\|){4}", rows[1]):
        raise SystemExit("Missing release table in README.md")
    links = {}
    for row in rows[2:]:
        cells = [cell.strip() for cell in row.strip().removeprefix("|").removesuffix("|").split("|")]
        if len(cells) != 4:
            raise SystemExit("Expected four columns in the release table")
        asset = re.fullmatch(r"`([^`]+)`", cells[0])
        link = re.fullmatch(r"\[[^\]]+\]\((https://[^\s)]+)\)", cells[3])
        if not asset or asset[1] not in ASSETS or asset[1] in links:
            raise SystemExit(f"Unexpected or duplicate release asset: {cells[0]}")
        name = asset[1]
        if not link or link[1] != BASE + name:
            raise SystemExit(f"Incorrect release link for {name}")
        if not re.fullmatch(r"[0-9]+\.[0-9]{2} MiB", cells[2]):
            raise SystemExit(f"Incorrect release size for {name}")
        links[name] = (link[1], cells[2])
    if links.keys() != ASSETS:
        raise SystemExit("Expected exactly one row per release asset in README.md")
    return links


def parse_release_table(text):
    return {name: url for name, (url, _) in parse_release_rows(text).items()}


def verify_assets(text, open_url):
    rows = parse_release_rows(text)
    failed = False
    for expected, name in parse_checksums(text):
        digest = hashlib.sha256()
        url, expected_size = rows[name]
        size = 0
        request = urllib.request.Request(url, headers=HEADERS)
        with open_url(request, timeout=60) as response:
            for chunk in iter(lambda: response.read(65536), b""):
                size += len(chunk)
                digest.update(chunk)
        actual = digest.hexdigest()
        actual_size = f"{size / 2**20:.2f} MiB"
        if actual_size != expected_size:
            print(f"SIZE {name}: listed {expected_size}, downloaded {actual_size}")
        ok = actual == expected and actual_size == expected_size
        print("OK" if ok else "MISMATCH", name, actual)
        if not ok:
            failed = True
    return int(failed)


def readme_urls(text):
    urls = sorted(set(re.findall(r"https://[^\s)<>\"\x27]+", text)))
    if not urls:
        raise SystemExit("No URLs found in README.md")
    return urls


def accepted_status(code):
    return code in (200, 302)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def head(url, opener, timeout):
    try:
        request = urllib.request.Request(url, method="HEAD", headers=HEADERS)
        with opener.open(request, timeout=timeout) as response:
            return response.status
    except urllib.error.HTTPError as error:
        error.close()
        return error.code
    except Exception as error:
        return str(error) or type(error).__name__


def verify_links(text, opener, clock=time.monotonic):
    urls = readme_urls(text)
    deadline = clock() + LINK_BUDGET
    tasks = queue.Queue()
    results = queue.Queue()
    for url in urls:
        tasks.put(url)

    def worker():
        while True:
            try:
                url = tasks.get_nowait()
            except queue.Empty:
                return
            remaining = deadline - clock()
            status = "TIMEOUT"
            if remaining > 0:
                status = head(url, opener, min(20, remaining))
                if clock() > deadline:
                    status = "TIMEOUT"
            results.put((url, status))

    # A socket timeout cannot bound DNS resolution. Daemon workers let the CLI
    # report every outstanding URL and exit even if a resolver is still blocked.
    for _ in range(min(len(urls), WORKERS)):
        threading.Thread(target=worker, daemon=True).start()
    statuses = {}
    while len(statuses) < len(urls):
        try:
            url, status = results.get(timeout=max(0, deadline - clock()))
        except queue.Empty:
            break
        statuses[url] = status
    for url in urls:
        print(statuses.get(url, "TIMEOUT"), url)
    return int(any(not accepted_status(statuses.get(url)) for url in urls))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("check", choices=["links", "assets"])
    args = parser.parse_args(argv)
    text = Path("README.md").read_text(encoding="utf-8")
    if args.check == "assets":
        return verify_assets(text, urllib.request.urlopen)
    parse_release_table(text)
    return verify_links(text, urllib.request.build_opener(NoRedirect))


if __name__ == "__main__":
    raise SystemExit(main())
