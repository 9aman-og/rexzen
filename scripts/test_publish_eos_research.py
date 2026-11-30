"""Check the research release allowlist, links and aggregate claim record."""

import json
from pathlib import Path
import tempfile
import unittest

from publish_bci_research import ASSETS as BCI_ASSETS
from publish_dense_research import ASSETS as DENSE_ASSETS
from publish_eos_research import ASSETS, EOS_MARKER, HOME_MARKER, RESEARCH_MARKER, ROUTE, SOURCE, publish


class ResearchPublisherTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.site = Path(self.folder.name)
        self.pages = {
            "index.html": HOME_MARKER + "</div>",
            "research/index.html": RESEARCH_MARKER + "</section>",
            "eos/index.html": EOS_MARKER,
            "sitemap.xml": "<urlset></urlset>",
            "brand/rexzen-wordmark.svg": "<svg/>",
        }
        for name, content in self.pages.items():
            path = self.site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def test_installs_only_reviewed_assets_and_links_four_surfaces(self) -> None:
        publish(self.site)
        target = self.site / ROUTE.strip("/")
        self.assertEqual({p.name for p in target.iterdir()}, ASSETS)
        for name in ("index.html", "research/index.html", "eos/index.html", "sitemap.xml"):
            self.assertIn(ROUTE, (self.site / name).read_text(encoding="utf-8"))
        self.assertEqual((target / "results.json").read_bytes(), (SOURCE / "results.json").read_bytes())
        with self.assertRaises(ValueError):
            publish(self.site)

    def test_incompatible_template_leaves_site_unchanged(self) -> None:
        bad = self.site / "eos/index.html"
        bad.write_text("Updated elsewhere", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactly one site marker"):
            publish(self.site)
        self.assertFalse((self.site / ROUTE.strip("/")).exists())
        self.assertEqual((self.site / "index.html").read_text(encoding="utf-8"), self.pages["index.html"])

    def test_study_shows_missed_target_and_overall_cost(self) -> None:
        data = json.loads((SOURCE / "results.json").read_text(encoding="utf-8"))
        html = (SOURCE / "index.html").read_text(encoding="utf-8")
        routine = data["outcomes"]["lowest_routine_approval_cell"]
        self.assertLess(routine["count"] / routine["total"], routine["target_rate"])
        self.assertLess(data["paired_payoff_differences"]["all_regimes_all_in_vs_unrestricted_fit"]["mean"], 0)
        for key in ("composed_without_new_map", "cached_repair_passed_fresh_checks", "lowest_routine_approval_cell"):
            row = data["outcomes"][key]
            self.assertIn(f"{row['count']}/{row['total']}", html)
        self.assertNotIn("investor", html.casefold())
        self.assertFalse(any("investor" in name.casefold() for name in (*BCI_ASSETS, *DENSE_ASSETS)))


if __name__ == "__main__":
    unittest.main()
