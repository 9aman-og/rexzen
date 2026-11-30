"""Apply the black Rexzen presentation only to public editorial pages."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
import shutil


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "site-presentation"
SHELL = {f"{name}/index.html" for name in (
    "2piarc", "about", "aman-agarwal", "devices", "ecosystem", "eos", "focus", "people",
    "privacy", "projects", "research", "rex-wm", "store", "vision",
)} | {"index.html"}
PAGES = {
    **dict.fromkeys(sorted(SHELL), "site"),
    "research/bci/index.html": "neural",
    "research/bci/technical.html": "document",
    "research/bci/dense-4096/index.html": "dense",
    "research/bci/dense-4096/engineering.html": "document",
    "research/actuator-map-reuse/index.html": "study",
}
HTML_TAG = re.compile(r"<html\b[^>]*>", re.I)
THEME_META = re.compile(r'<meta\s+name="theme-color"\s+content="[^"]*"\s*/?>', re.I)


def themed(markup: str, kind: str, css: str, motion: str) -> str:
    """Attach dark styling without replacing content, forms, or app state."""
    if kind not in set(PAGES.values()) or markup.count("</head>") != 1 or "data-rexzen-theme=" in markup:
        raise ValueError("Expected a fresh supported page")
    tags = HTML_TAG.findall(markup)
    if len(tags) != 1:
        raise ValueError("Expected one HTML root")
    markup = markup.replace(tags[0], tags[0][:-1] + f' data-rexzen-theme="{kind}">', 1)
    tag = '<meta name="theme-color" content="#080809">'
    if THEME_META.search(markup):
        markup = THEME_META.sub(tag, markup, count=1)
        tag = ""
    active_motion = f'<script type="module" src="{motion}"></script>' if "data-rx-entrance" in markup or "data-rx-reveal" in markup else ""
    return markup.replace("</head>", tag + f'<link rel="stylesheet" href="{css}">' + active_motion + "</head>", 1)


def publish(site: Path) -> None:
    """Install immutable presentation assets and opt in verified routes."""
    styles, cinema = SOURCE / "black.css", SOURCE / "cinema.js"
    location = site / "assets/site"
    assets = {location / "rexzen-black.css": styles, location / "rexzen-cinema.js": cinema}
    versions = {output.name: hashlib.sha256(source.read_bytes()).hexdigest()[:12] for output, source in assets.items()}
    links = {name: f"/assets/site/{name}?v={version}" for name, version in versions.items()}
    edits = {}
    for page, kind in PAGES.items():
        file = site / page
        if file.is_symlink():
            raise ValueError(f"Unexpected symlink in built site: {file}")
        edits[file] = themed(file.read_text(encoding="utf-8"), kind,
                             links["rexzen-black.css"], links["rexzen-cinema.js"])
    if any(path.exists() for path in assets):
        raise ValueError("Black presentation assets are already staged")
    for output, source in assets.items():
        shutil.copyfile(source, output)
    for file, markup in edits.items():
        file.write_text(markup, encoding="utf-8", newline="\n")
    print(f"Applied the black presentation to {len(edits)} public routes. Aero app and auth routes are unchanged.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    publish(parser.parse_args().site)
