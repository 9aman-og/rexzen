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
    **dict.fromkeys(sorted(SHELL - {"index.html"}), "site"),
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

    # The light homepage uses the same motion module as the dark public pages.
    home = site / "index.html"
    revision = hashlib.sha256((SOURCE / "home.css").read_bytes()).hexdigest()[:12]
    markup = home.read_text(encoding="utf-8")
    markup = markup.replace('href="/assets/site/rexzen-home.css"', f'href="/assets/site/rexzen-home.css?v={revision}"')
    motion = '<script type="module" src="' + links["rexzen-cinema.js"] + '"></script>'
    home.write_text(markup.replace("</head>", motion + "</head>", 1), encoding="utf-8", newline="\n")

    # Remove obsolete generated campaigns and fictional interface marketing.
    retired = {
        "images/2piarc-aero-hero.webp", "images/2piarc-aero-hero-720.webp",
        "images/aero-signal-studio.webp", "images/aero-view-locket-campaign.webp",
        "images/aero-buds-campaign.webp", "assets/site/store/field-tee.webp",
        "assets/site/store/lab-print.webp",
    }
    retired_names = {Path(name).name for name in retired}
    figure = re.compile(r"<figure\b[^>]*>.*?</figure>", re.S | re.I)
    for page in sorted(site.rglob("*.html")):
        markup = page.read_text(encoding="utf-8")
        markup = figure.sub(lambda m: "" if any(n in m.group() for n in retired_names) else m.group(), markup)
        for name in retired_names:
            markup = re.sub(r'<img\b[^>]*(?:src|srcset)="[^"]*' + re.escape(name) + r'[^"]*"[^>]*>', "", markup, flags=re.I)
        page.write_text(markup, encoding="utf-8", newline="\n")
    for name in retired:
        path = site / name
        if path.exists() and not path.is_symlink():
            path.unlink()
    provenance = site / "assets/site/media-provenance.json"
    for provenance in (provenance, site / "MEDIA_PROVENANCE.json"):
        if provenance.is_file():
            import json
            records = json.loads(provenance.read_text())
            for key, rows in records.items():
                if isinstance(rows,list):
                    records[key]=[row for row in rows if not isinstance(row,dict) or row.get("file") not in retired]
            provenance.write_text(json.dumps(records,indent=2)+"\n")
    # Shared UI polish applies to actual Aero screens and keeps account data intact.
    ui = site / "assets/apps/assistant/meeting-ui.css"
    ui.write_text(""".hero .eyebrow,.hero-identity{display:none}.hero{min-height:0;padding:30px 0 18px;background:none!important;border:0!important;box-shadow:none!important}.hero::before,.hero::after{display:none!important}.new-chat{white-space:nowrap;font-size:13px;gap:8px}.new-chat kbd{display:none}.hero h1{font-size:clamp(32px,4.4vw,52px);font-weight:430;letter-spacing:-.05em}.intro{font-size:16px;line-height:1.6}.composer{border-radius:15px;box-shadow:none}.quick-prompts{gap:8px}.quick-prompts button{min-height:42px;border-radius:7px}.view-heading h1{font-size:clamp(29px,4vw,42px)}.list-item,.memory-card{box-shadow:none}.main-wrap>header{min-height:60px}.hero-copy{max-width:670px}.chat-page{max-width:920px}.signin-wrap{gap:12px}.signin-wrap button{min-height:46px}#notice{line-height:1.6}#notice[hidden]{display:none}@media(max-width:760px){.hero{padding-top:25px}.hero h1{font-size:37px}.composer{margin-top:14px}.composer-note{font-size:12px}.quick-prompts{grid-template-columns:repeat(2,minmax(0,1fr))}.quick-prompts button{padding:10px;font-size:13px}}""",encoding="utf-8")
    for page in (site / "aero").rglob("index.html"):
        markup = page.read_text(encoding="utf-8")
        if "/assets/apps/assistant/assistant.js" in markup:
            markup = markup.replace("</head>",'<link rel="stylesheet" href="/assets/apps/assistant/meeting-ui.css"></head>',1)
            page.write_text(markup,encoding="utf-8",newline="\n")
    print(f"Applied the black presentation to {len(edits)} public routes. Aero app and auth routes are unchanged.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    publish(parser.parse_args().site)
