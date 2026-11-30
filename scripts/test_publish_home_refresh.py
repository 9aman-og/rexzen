"""Keep device concepts and app links in scope during the homepage refresh."""

from pathlib import Path
import hashlib
import re
import tempfile
import unittest

from publish_bci_research import ASSETS, publish as publish_neural
from publish_home_refresh import DESIGN, HERO_ART, HERO_SHA256, Links, MODEL, PACK, STYLES, publish


class SiteRefresh(unittest.TestCase):
    def test_keeps_glasses_but_removes_dock_downloads(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            site = Path(name)
            for ref in Links((DESIGN / "home.html").read_text(encoding="utf-8")).paths:
                if ref.startswith("#") or ref == HERO_ART:
                    continue
                relative = ref.split("#", 1)[0].lstrip("/")
                path = site / (relative + "index.html" if relative.endswith("/") else relative)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture", encoding="utf-8")
            (site / "index.html").write_text("<head></head><main>Old site</main><footer>Public links</footer>", encoding="utf-8")
            actions = f'<div class="rx-actions"><a class="rx-button" href="{PACK}" download>Download dock</a><a href="{MODEL}?v=3" download>GLB</a></div>'
            for page, doc in {
                "store/index.html": f"<main><article>Aero Glasses</article><article>Aero Desk Dock{actions}</article></main>",
                "vision/index.html": f'<main><article>Aero Glasses</article><article data-model="{MODEL}">Aero Desk Dock{actions}</article></main>',
                PACK.lstrip("/"): "test package",
            }.items():
                path = site / page
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(doc, encoding="utf-8")
            publish(site)
            self.assertTrue((site / STYLES.lstrip("/")).is_file())
            poster = site / HERO_ART.lstrip("/")
            self.assertEqual(hashlib.sha256(poster.read_bytes()).hexdigest(), HERO_SHA256)
            home = (site / "index.html").read_text(encoding="utf-8")
            self.assertIn("Make humans", home)
            self.assertIn("<footer>Public links</footer>", home)
            self.assertIn("/aero/download/", home)
            for page in ("store", "vision"):
                text = (site / page / "index.html").read_text(encoding="utf-8")
                self.assertIn("Aero Glasses", text)
                self.assertNotIn(PACK, text)
                self.assertNotRegex(text, re.escape(MODEL) + r'[^>]*download')
            self.assertIn(MODEL, (site / "vision/index.html").read_text(encoding="utf-8"))
            self.assertFalse((site / PACK.lstrip("/")).exists())

    def test_neural_replay_stays_out_of_the_public_payload(self) -> None:
        source = DESIGN.parent / "public-research" / "bci"
        with tempfile.TemporaryDirectory() as name:
            site = Path(name)
            (site / "research").mkdir()
            (site / "research/index.html").write_text("<main>Research</main>", encoding="utf-8")
            (site / "sitemap.xml").write_text("<urlset></urlset>", encoding="utf-8")
            publish_neural(source, site)
            neural = site / "research/bci"
            self.assertEqual({p.name for p in neural.iterdir()}, set(ASSETS))
            self.assertFalse((neural / "demo.html").exists())
            self.assertNotIn("interaction replay", (neural / "index.html").read_text(encoding="utf-8").casefold())
            self.assertTrue((neural / "benchmark.json").is_file())


if __name__ == "__main__":
    unittest.main()
