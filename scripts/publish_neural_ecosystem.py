"""Retire the old Signal presentation while keeping Aero and device research."""

from __future__ import annotations

import argparse
from pathlib import Path
import re

from publish_home_refresh import ARTICLE, DESIGN, MAIN, Links, one, replace, text_mirrors


SIGNAL_SECTION = re.compile(r'<section\b[^>]*\bid="signal"[^>]*>.*?</section>', re.DOTALL)
SIGNAL_LINK = re.compile(r'<a\b[^>]*\bhref="(?:/devices/)?#signal"[^>]*>[^<]*</a>')
SIGNAL_SCRIPT = re.compile(r'<script\b[^>]*\bsrc="/assets/site/devices/signal-demo\.js(?:\?[^"]*)?"[^>]*>\s*</script>')
SIGNAL_CARD = re.compile(r"\bAero Signal\b", re.I)
CAP = "/research/bci/dense-4096/black-cap-shell.webp"
OLD_HERO = re.compile(r"/images/2piarc-aero-hero(?:-720)?\.webp")


def drop_signal_card(markup: str, page: str) -> str:
    match = [m for m in ARTICLE.finditer(markup) if SIGNAL_CARD.search(m.group())]
    if len(match) != 1:
        raise ValueError(f"Expected exactly one Signal card in {page}")
    return replace(markup, match[0], "")


def publish(site: Path) -> None:
    pages = {name: site / (f"{name}/index.html" if name != "index" else "index.html")
             for name in ("index", "devices", "ecosystem", "store", "vision")}
    content = {name: file.read_text(encoding="utf-8") for name, file in pages.items()}
    content["index"] = OLD_HERO.sub(CAP, content["index"])

    devices = content["devices"]
    devices = replace(devices, one(SIGNAL_SECTION, devices, "Signal workbench"), "")
    devices = drop_signal_card(devices, "devices")
    devices = SIGNAL_LINK.sub('<a href="/research/bci/">Rexzen Neural</a>', devices)
    content["devices"] = SIGNAL_SCRIPT.sub("", devices).replace(
        "Explore the screened Aero Locket, slim Aero Glasses, and Aero Signal EEG bench. Download CAD, drawings, and bench electronics.",
        "Explore Aero Glasses, Aero Locket and the Neural cap concept.",
    ).replace(
        "The printed parts are for inert fit and assembly checks. Signal analysis uses its own artificial source.",
        "The files document fit and assembly studies.",
    )

    store = content["store"].replace("Aero View and Signal", "Aero device concepts")
    content["store"] = drop_signal_card(store, "store")
    content["vision"] = SIGNAL_LINK.sub('<a class="rx-link" href="/research/bci/">Rexzen Neural</a>', content["vision"])
    content["vision"] = content["vision"].replace(
        "Inspect the Locket and Glasses models, mounting studies and early Signal fixtures. The files document mechanical fit and bench designs.",
        "See the Locket and Glasses designs and the black Neural cap.",
    )
    ecosystem = (DESIGN / "ecosystem.html").read_text(encoding="utf-8").strip()
    for link in Links(ecosystem).paths:
        if not link.startswith("/"):
            continue
        target = site / link.split("#", 1)[0].lstrip("/")
        if target.is_dir():
            target /= "index.html"
        if not target.is_file():
            raise ValueError(f"Missing ecosystem target: {link}")
    content["ecosystem"] = replace(content["ecosystem"], one(MAIN, content["ecosystem"], "ecosystem"), ecosystem)
    content["ecosystem"] = content["ecosystem"].replace(
        "Aero View and Aero Signal CAD concept render", "D4096 black cap concept render",
    ).replace("/assets/site/ecosystem/aero-ecosystem.webp", CAP)
    for name, html in content.items():
        if re.search(r'\bAero Signal\b|aero-signal-studio\.webp|2piarc-aero-hero|#signal-control|#signal-density', html, re.I):
            raise ValueError(f"Retired presentation remains in {name}")
    # Preserve unrelated statements and the original report files in the source repository.
    mirrors = text_mirrors(site, {k: v for k, v in content.items() if k != "index"})
    for name, page in pages.items():
        page.write_text(content[name], encoding="utf-8", newline="\n")
    for file, text in mirrors.items():
        file.write_text(text, encoding="utf-8", newline="\n")
    print("Replaced Signal presentations with the Neural cap, preserving Aero Glasses.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    publish(parser.parse_args().site)
