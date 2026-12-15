#!/usr/bin/env python3
"""Tests for the script that builds the Preview section of a pull request body."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from preview_links import PreviewHostUnavailable, is_page, preview_host, preview_section, preview_url, title_of


class PreviewHostTest(unittest.TestCase):
    def test_lowercases_the_branch(self):
        self.assertEqual(preview_host("Find-components-over-rest"), "extole-find-components-over-rest.mintlify.site")

    def test_turns_a_slash_into_a_hyphen(self):
        self.assertEqual(preview_host("docs/loyalty-content-gaps"), "extole-docs-loyalty-content-gaps.mintlify.site")

    def test_refuses_a_character_a_host_cannot_carry(self):
        with self.assertRaises(PreviewHostUnavailable):
            preview_host("v4.0.0_slug")

    def test_refuses_a_label_over_the_dns_limit(self):
        with self.assertRaises(PreviewHostUnavailable):
            preview_host("a" * 57)

    def test_accepts_a_label_at_the_dns_limit(self):
        self.assertEqual(preview_host("a" * 56), "extole-" + "a" * 56 + ".mintlify.site")


class PageTest(unittest.TestCase):
    def test_a_content_page_is_a_page(self):
        self.assertTrue(is_page("technical/platform-integrations/rest-apis/find-components-over-rest.mdx"))

    def test_an_api_reference_page_is_left_out(self):
        self.assertFalse(is_page("api-reference/getting-started/overview.mdx"))

    def test_a_skill_file_is_left_out(self):
        self.assertFalse(is_page(".agents/skills/product-docs-authoring/SKILL.md"))

    def test_the_url_drops_the_extension(self):
        self.assertEqual(
            preview_url("extole-eng-1.mintlify.site", "guides/rewards/reward-rules.mdx"),
            "https://extole-eng-1.mintlify.site/guides/rewards/reward-rules",
        )


class TitleTest(unittest.TestCase):
    def test_reads_the_frontmatter_title(self):
        self.assertEqual(title_of('---\ntitle: "Reward Rules"\ndescription: x\n---\n\nBody', "fallback"), "Reward Rules")

    def test_ignores_a_title_line_in_the_body(self):
        self.assertEqual(title_of("---\ndescription: x\n---\n\ntitle: Not This", "guides/a.mdx"), "guides/a.mdx")

    def test_falls_back_to_the_path_without_frontmatter(self):
        self.assertEqual(title_of("Body only", "guides/a.mdx"), "guides/a.mdx")


class PreviewSectionTest(unittest.TestCase):
    def test_marks_a_new_page(self):
        self.assertEqual(
            preview_section("extole-eng-1.mintlify.site", [
                ("guides/a.mdx", "A", True),
                ("guides/b.mdx", "B", False),
            ]),
            "## Preview\n\n"
            "- [A](https://extole-eng-1.mintlify.site/guides/a) (new)\n"
            "- [B](https://extole-eng-1.mintlify.site/guides/b)",
        )


if __name__ == "__main__":
    unittest.main()
