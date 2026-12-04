"""Regression checks for packaging the complete Sketch build."""

import argparse
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_site


class BuildSiteTests(unittest.TestCase):
    def test_includes_shared_lazy_and_nested_assets(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            website = root / "website"
            website.mkdir()
            (website / "index.html").write_text(
                f"<html><body>{build_site.FOOTER_MARKER}</body></html>"
            )
            (website / "includes").mkdir()
            footer = '<footer class="site-footer"><p>© 2026 ExoSett · Patent pending</p></footer>'
            (website / "includes/footer.inc").write_text(footer)
            bundle = root / "dist"
            files = {
                "sketch.js": 'import "./building.js";',
                "sketch.css": "canvas {}",
                "building.js": "export {};",
                "2026xmas.js": "export {};",
                "assets/example.svg": "<svg/>",
            }
            for name, content in files.items():
                target = bundle / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)
            output = root / "output"
            args = argparse.Namespace(sketch_dist=bundle, output=output)
            with patch.object(build_site, "ROOT", website), patch.object(
                build_site, "arguments", return_value=args
            ):
                self.assertEqual(build_site.main(), 0)
            html = (output / "index.html").read_text()
            self.assertIn(footer, html)
            self.assertNotIn(build_site.FOOTER_MARKER, html)
            self.assertFalse((output / "includes").exists())
            for name, content in files.items():
                self.assertEqual(
                    (output / "design/sketch/assets" / name).read_text(), content
                )

    def test_rejects_missing_duplicate_or_inline_footer(self):
        for html in (
            "<body></body>",
            build_site.FOOTER_MARKER * 2,
            build_site.FOOTER_MARKER + '<footer class="site-footer"></footer>',
        ):
            with self.subTest(html=html), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / "includes").mkdir()
                (root / "includes/footer.inc").write_text('<footer class="site-footer"></footer>')
                output = root / "output"
                (output / "nested").mkdir(parents=True)
                (output / "nested/index.html").write_text(html)
                with patch.object(build_site, "ROOT", root), self.assertRaises(SystemExit):
                    build_site.add_shared_footer(output)


if __name__ == "__main__":
    unittest.main()
