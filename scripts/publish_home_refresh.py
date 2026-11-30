"""Apply the tracked Rexzen home design and unpublish the dock downloads."""

from __future__ import annotations

import argparse
from base64 import b64decode
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit


DESIGN = Path(__file__).resolve().parents[1] / "site-presentation"
STYLES = "/assets/site/rexzen-home.css"
STYLES_LINK = f'<link rel="stylesheet" href="{STYLES}">'
HERO_ART = "/images/rexzen-device-concepts.webp"
HERO_SHA256 = "fb4b81b51010346e4bc5ac78c18bbb3a4d673f241fc2e0a3240167c6326bb2e5"
SOCIAL_IMAGE = re.compile(r'(<meta (?:name|property)="(?:og|twitter):image" content=")[^"]+("\s*/?>)')
PACK = "/assets/site/devices/aero-dock-fit-pack.zip"
MODEL = "/assets/site/devices/aero-dock.glb"
MAIN = re.compile(r"<main\b[^>]*>.*?</main>", re.DOTALL)
ARTICLE = re.compile(r"<article\b[^>]*>.*?</article>", re.DOTALL)
ACTIONS = re.compile(r'<div class="rx-actions">\s*<a[^>]+href="' + re.escape(PACK) + r'"[^>]*>.*?</a>\s*'
                     r'<a[^>]+href="' + re.escape(MODEL) + r'(?:\?[^"]*)?"[^>]*>.*?</a>\s*</div>', re.DOTALL)


class Links(HTMLParser):
    def __init__(self, html: str) -> None:
        super().__init__()
        self.paths: set[str] = set()
        self.feed(html)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for key, value in attrs:
            if value and key in {"href", "src"}:
                self.paths.add(value)
            if value and key == "srcset":
                self.paths.update(candidate.strip().split()[0] for candidate in value.split(","))


class PageText(HTMLParser):
    """Keep the existing public text mirror aligned with its actual page."""

    boundaries = {"br", "dd", "dt", "figcaption", "h1", "h2", "h3", "li", "p", "section", "summary"}

    def __init__(self, markup: str) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip = 0
        self.feed(markup)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self.skip += 1
        if tag in self.boundaries:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self.skip -= 1
        if tag in self.boundaries:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)

    def render(self) -> str:
        body = "\n".join(line.strip() for line in "".join(self.parts).splitlines())
        return re.sub(r"\n{3,}", "\n\n", body).strip() + "\n"


def one(pattern: re.Pattern[str], text: str, label: str) -> re.Match[str]:
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"Expected one {label}, found {len(matches)}")
    return matches[0]


def replace(text: str, match: re.Match[str], value: str) -> str:
    return text[:match.start()] + value + text[match.end():]


def text_mirrors(site: Path, pages: dict[str, str]) -> dict[Path, str]:
    full = site / "llms-full.txt"
    if not full.exists():
        return {}
    bundle = full.read_text(encoding="utf-8")
    edits = {}
    for slug, markup in pages.items():
        file = site / f"{slug}.md"
        prior = file.read_text(encoding="utf-8")
        header, source, _ = prior.split("\n\n", 2)
        rebuilt = f"{header}\n\n{source}\n\n" + PageText(one(MAIN, markup, slug).group()).render()
        if bundle.count(prior) != 1:
            raise ValueError(f"Outdated text mirror for {slug}")
        bundle = bundle.replace(prior, rebuilt, 1)
        edits[file] = rebuilt
    return {**edits, full: bundle}


def publish(site: Path, design: Path = DESIGN) -> None:
    index, store, vision = [site / page for page in ("index.html", "store/index.html", "vision/index.html")]
    home = (design / "home.html").read_text(encoding="utf-8").strip()
    css = design / "home.css"
    # The reviewed WebP is stored as text to match the repository's source transport.
    hero = b64decode(b"".join((design / "device-concepts.webp.b64").read_bytes().split()), validate=True)
    if hashlib.sha256(hero).hexdigest() != HERO_SHA256:
        raise ValueError("Unexpected homepage concept image checksum")
    if one(MAIN, home, "homepage template").group() != home or not css.is_file():
        raise ValueError("Incomplete homepage source")
    for ref in Links(home).paths:
        parsed = urlsplit(ref)
        if parsed.scheme or parsed.netloc:
            raise ValueError(f"The homepage must use deployed Rexzen assets: {ref}")
        if parsed.path == HERO_ART:
            continue
        path = site / parsed.path.lstrip("/")
        if path.is_dir():
            path /= "index.html"
        if not path.is_file():
            raise ValueError(f"Missing homepage link target: {ref}")

    original = index.read_text(encoding="utf-8")
    if STYLES in original or original.count("</head>") != 1:
        raise ValueError("Unexpected homepage head")
    updated = replace(original, one(MAIN, original, "live homepage"), home)
    updated = SOCIAL_IMAGE.sub(lambda match: match[1] + "https://rexzen.si" + HERO_ART + match[2], updated)
    updated = updated.replace("</head>", STYLES_LINK + "</head>", 1)

    catalog = store.read_text(encoding="utf-8")
    cards = [item for item in ARTICLE.finditer(catalog) if PACK in item.group()]
    if len(cards) != 1:
        raise ValueError("Expected one dock card in the store")
    catalog = replace(catalog, cards[0], "")
    device = vision.read_text(encoding="utf-8")
    device = replace(device, one(ACTIONS, device, "dock download group"), "")
    archive = site / PACK.lstrip("/")
    if PACK in catalog or PACK in device or not archive.is_file() or archive.is_symlink():
        raise ValueError("Unexpected dock download references or file")

    mirrors = text_mirrors(site, {"index": updated, "store": catalog, "vision": device})
    shutil.copyfile(css, site / STYLES.lstrip("/"))
    poster = site / HERO_ART.lstrip("/")
    poster.parent.mkdir(parents=True, exist_ok=True)
    poster.write_bytes(hero)
    for path, value in {index: updated, store: catalog, vision: device, **mirrors}.items():
        path.write_text(value, encoding="utf-8", newline="\n")
    archive.unlink()
    print("Updated the home page and removed the dock package and its download links.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    publish(parser.parse_args().site)
