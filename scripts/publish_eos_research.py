"""Publish the EOS actuator-map study after the connected-site build."""

from __future__ import annotations

import argparse
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import shutil
from urllib.parse import urlsplit


ROUTE = "/research/actuator-map-reuse/"
TITLE = "Reusing actuator maps in a changing simulator"
URL = "https://rexzen.si" + ROUTE
ASSETS = {"index.html", "study.css", "results.json"}
SOURCE = Path(__file__).resolve().parents[1] / "public-research" / "actuator-map-reuse"
HOME_MARKER = '<div class="rx-project-list">'
RESEARCH_MARKER = '<section class="rx-research rx-page" aria-labelledby="research-work">'
EOS_MARKER = '<a class="text-link" href="#status">Research status</a>'


HOME_STUDY = f"""
        <article class="rx-project-row">
          <div><h3><a href="{ROUTE}">{escape(TITLE)}</a></h3><p class="rx-project-status">New research note</p></div>
          <p>In a 3D simulation, combining known repairs kept redundant maps out of the library. Verification still cost time and payoff.</p>
          <a class="rx-link" href="{ROUTE}">Read the study</a>
        </article>"""

RESEARCH_STUDY = f"""
<section class="rx-band" id="latest-study" aria-labelledby="actuator-map-title">
  <div class="rx-container rx-section rx-split">
    <div class="rx-prose">
      <p class="rx-kicker">EOS research note · 30 November 2026</p>
      <h2 id="actuator-map-title">{escape(TITLE)}</h2>
      <p>When an actuator changed, our simulated controller could combine maps it already knew. We measured what it saved, what it cost to check, and when a previously valid repair stopped working.</p>
      <div class="rx-actions"><a class="rx-button" href="{ROUTE}">Read the study</a><a class="rx-link" href="{ROUTE}results.json">Aggregate data</a></div>
    </div>
    <div class="rx-prose">
      <p><strong>192 of 192</strong> composition cases needed no new map.</p>
      <p><strong>43 of 64</strong> repairs passed in the weakest routine test cell.</p>
      <p>Controlled simulation, not a hardware result.</p>
    </div>
  </div>
</section>
"""


class StudyLinks(HTMLParser):
    """Collect links and anchor IDs from the standalone study page."""

    def __init__(self, html: str) -> None:
        super().__init__()
        self.links: list[str] = []
        self.ids: set[str] = set()
        self.feed(html)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if value and name in {"href", "src"}:
                self.links.append(value)
            if value and name == "id":
                if value in self.ids:
                    raise ValueError(f"Duplicate study anchor: {value}")
                self.ids.add(value)


def replace_once(content: str, marker: str, replacement: str) -> str:
    """Fail if the source template moved or its marker is ambiguous."""
    if content.count(marker) != 1:
        raise ValueError(f"Expected exactly one site marker: {marker}")
    return content.replace(marker, replacement, 1)


def publish(site: Path, source: Path = SOURCE) -> None:
    """Install only the public study files and link them from existing pages."""
    target = site / ROUTE.strip("/")
    if target.exists() or target.is_symlink():
        raise ValueError(f"Expected a fresh study route: {target}")
    if {p.name for p in source.iterdir()} != ASSETS:
        raise ValueError("The study folder does not match the public asset allowlist")
    for name in ASSETS:
        asset = source / name
        if asset.is_symlink() or not asset.is_file() or not asset.stat().st_size:
            raise ValueError(f"Invalid study asset: {asset}")

    study = (source / "index.html").read_text(encoding="utf-8")
    if f'<link rel="canonical" href="{URL}">' not in study:
        raise ValueError("The study canonical URL is missing")
    links = StudyLinks(study)
    for link in links.links:
        url = urlsplit(link)
        if url.scheme or url.netloc:
            continue
        if not url.path:
            if url.fragment not in links.ids:
                raise ValueError(f"Missing study anchor: {link}")
        elif url.path.startswith("/"):
            existing = site / url.path.lstrip("/")
            if existing.is_dir():
                existing /= "index.html"
            if not existing.is_file():
                raise ValueError(f"Missing website target: {link}")
        elif url.path not in ASSETS:
            raise ValueError(f"Missing study asset: {link}")

    replacements = {
        "index.html": (HOME_MARKER, HOME_MARKER + HOME_STUDY),
        "research/index.html": (RESEARCH_MARKER, RESEARCH_STUDY + RESEARCH_MARKER),
        "eos/index.html": (EOS_MARKER, EOS_MARKER + f'<a class="text-link" href="{ROUTE}">Read the actuator-map study</a>'),
        "sitemap.xml": ("</urlset>", f"  <url><loc>{URL}</loc></url>\n</urlset>"),
    }
    edits: dict[Path, str] = {}
    for name, (marker, replacement) in replacements.items():
        page = site / name
        if page.is_symlink():
            raise ValueError(f"Unexpected link where a built page belongs: {page}")
        content = page.read_text(encoding="utf-8")
        if ROUTE in content:
            raise ValueError(f"Study already linked from {page}")
        edits[page] = replace_once(content, marker, replacement)

    target.mkdir()
    for name in sorted(ASSETS):
        shutil.copyfile(source / name, target / name)
    for page, content in edits.items():
        page.write_text(content, encoding="utf-8", newline="\n")
    print(f"Published {len(ASSETS)} study files at {ROUTE}; linked three pages and the sitemap")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    publish(parser.parse_args().site)
