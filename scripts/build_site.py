#!/usr/bin/env python3
"""Assemble the ExoSett website with a built ExoSett Sketch bundle."""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FOOTER_MARKER = "<!-- include: footer -->"
CLOUDFLARE_WEB_ANALYTICS = """<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "fd72b63d8c184f29a57b810f6768059c"}'></script><!-- End Cloudflare Web Analytics -->"""


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sketch-dist", required=True, type=Path)
    parser.add_argument("--output", default=ROOT / "_site", type=Path)
    return parser.parse_args()


def ignored(directory: str, names: list[str]) -> set[str]:
    excluded = {".git", ".vscode", "_site", "__pycache__", ".DS_Store", "node_modules", "includes"}
    # Static deployment does not process the R&R notes' published: false flag.
    if Path(directory).is_relative_to(ROOT / "about/research-and-reading"):
        excluded.update({"synopses.md", "README.md"})
    return set(names) & excluded


def add_shared_footer(output: Path) -> None:
    footer = (ROOT / "includes" / "footer.inc").read_text(encoding="utf-8").strip()
    if footer.count('<footer class="site-footer">') != 1 or footer.count("</footer>") != 1:
        raise SystemExit("Expected exactly one site footer in includes/footer.inc")
    for page in output.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        if html.count(FOOTER_MARKER) != 1 or re.search(r"<footer\b", html):
            raise SystemExit(f"Expected exactly one shared footer marker and no inline footer in {page}")
        html = html.replace(FOOTER_MARKER, footer.replace("\n", "\n    "))
        page.write_text(html, encoding="utf-8")


def add_cloudflare_web_analytics(output: Path) -> None:
    for page in output.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        if CLOUDFLARE_WEB_ANALYTICS in html:
            raise SystemExit(f"Cloudflare Web Analytics is already present in {page}")
        if html.count("</body>") != 1:
            raise SystemExit(f"Expected exactly one closing body tag in {page}")
        page.write_text(
            html.replace("</body>", f"{CLOUDFLARE_WEB_ANALYTICS}</body>"),
            encoding="utf-8",
        )


def main() -> int:
    args = arguments()
    sketch_dist = args.sketch_dist.resolve()
    output = args.output.resolve()
    expected = [sketch_dist / "sketch.js", sketch_dist / "sketch.css"]

    missing = [path for path in expected if not path.is_file()]
    if missing:
        names = ", ".join(str(path) for path in missing)
        raise SystemExit(f"Sketch build is incomplete; missing: {names}")
    if output == ROOT or output in ROOT.parents:
        raise SystemExit("Output must not be the website source directory or one of its parents.")

    if output.exists():
        shutil.rmtree(output)
    shutil.copytree(ROOT, output, ignore=ignored)
    add_shared_footer(output)
    add_cloudflare_web_analytics(output)

    assets = output / "design" / "sketch" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    # Vite emits shared and lazy-loaded chunks alongside the entry point.
    # Publish the complete output so every generated import can resolve.
    shutil.copytree(sketch_dist, assets, dirs_exist_ok=True)

    print(f"Combined website assembled at {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
