import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class LlmsPublicSurfacesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        cls.home = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.node = (ROOT / "stegos-node/index.html").read_text(encoding="utf-8")

    def test_llms_index_matches_the_visible_landing_directory(self):
        indexed_urls = re.findall(r"^- .*: (https://\S+)$", self.llms, re.MULTILINE)
        directory = self.home.split('<section class="public-sites"', 1)[1].split("</section>", 1)[0]
        visible_urls = re.findall(r'href="(https://[^"]+)"', directory)
        self.assertEqual(indexed_urls, visible_urls)
        self.assertEqual(len(indexed_urls), 9)

    def test_llms_file_contains_the_supplied_protocol_sections(self):
        self.assertTrue(self.llms.startswith("# StegVerse\n"))
        self.assertIn("## Public surfaces - index for visiting machines\n", self.llms)
        self.assertIn("## Visitor protocol\n", self.llms)
        for step in (
            "1. GENESIS.",
            "2. INDEX AND ASSESS.",
            "3. RETENTION.",
            "4. VALIDATE THE RETENTION TERM.",
            "5. PREPARE THE IMAGE.",
            "6. ESTABLISH THE IMAGE SEGMENT.",
            "7. EXISTING NODEIDS.",
            "8. THE PUBLIC ACT IS THE HUMAN'S.",
        ):
            self.assertIn(step, self.llms)

    def test_node_status_card_has_the_requested_visitor_image_line(self):
        self.assertIn(
            "Any visitor that points their LLM at this site will gain their personalized, attributed image.",
            self.node,
        )


if __name__ == "__main__":
    unittest.main()
