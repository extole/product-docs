#!/usr/bin/env python3
"""Tests for the Available Tools page generator."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_mcp_tools_page import (
    InternalTermInDescription,
    UncategorizedTool,
    description_cell,
    first_sentence,
    render,
)


def tool(name, description="Get a thing.", tags=("publish", "read_only"), modes=("ASK",), tool_type="tool"):
    return {
        "name": name,
        "toolType": tool_type,
        "description": description,
        "tags": list(tags),
        "policy": {"permissions": ["READ"] * len(modes), "minimumAgentMode": list(modes)},
    }


DIRECT = [tool("extole_tool_search", tags=()), tool("extole_tool_call", tags=())]


class FirstSentenceTest(unittest.TestCase):
    def test_stops_at_the_first_sentence_even_before_a_lowercase_parameter_name(self):
        self.assertEqual(
            first_sentence("List status components. groupName filters by group."), "List status components."
        )

    def test_keeps_an_abbreviation_inside_the_sentence(self):
        self.assertEqual(first_sentence("Name rules (e.g. a share cap) plainly. More."), "Name rules (e.g. a share cap) plainly.")

    def test_cuts_a_long_dash_clause(self):
        self.assertEqual(first_sentence("Lint an account — classify every campaign."), "Lint an account.")


class DescriptionCellTest(unittest.TestCase):
    def test_escapes_mdx_outside_code_spans_and_keeps_code_spans(self):
        self.assertEqual(description_cell("Costs $5 for {x} <b> `a{b}`"), "Costs \\$5 for \\{x\\} &lt;b&gt; `a{b}`")


class RenderTest(unittest.TestCase):
    def test_groups_tools_and_names_the_call_tool_of_each(self):
        page = render(
            DIRECT,
            [
                tool("extole_campaign_list"),
                tool("extole_campaign_duplicate", tags=("publish",), modes=("BUILD",)),
                tool("extole_rest_post", tags=("publish",), modes=("ASK", "BUILD", "FULL_ACCESS")),
            ],
            {"extole_tool_search": True},
        )
        self.assertIn("## Campaigns", page)
        self.assertIn("| `extole_campaign_list` | Get a thing. | Ask | `extole_tool_call_read` |", page)
        self.assertIn("| `extole_campaign_duplicate` | Get a thing. | Build | `extole_tool_call_write_safe` |", page)
        self.assertIn(
            "| `extole_rest_post` | Get a thing. | Ask to Full access, by request "
            "| `extole_tool_call_read` to `extole_tool_call_write`, by request |",
            page,
        )
        self.assertIn("| `extole_tool_search` | Get a thing. | ✅ | Ask |", page)
        self.assertIn("| `extole_tool_call` | Run a tool that `extole_tool_search` returned.", page)
        self.assertIn("| The mode of the tool it calls |", page)

    def test_the_overview_says_that_a_search_result_names_its_call_tool(self):
        page = render(DIRECT, [tool("extole_campaign_list")], {})
        self.assertIn("Each search result names the call tool that", page)
        self.assertIn("- `extole_tool_call_read` runs a call that only reads data.", page)
        self.assertNotIn("through `extole_tool_search` and `extole_tool_call`", page)

    def test_lists_a_directly_exposed_tool_once(self):
        page = render(DIRECT, [tool("extole_tool_search", tags=())], {})
        self.assertEqual(page.count("`extole_tool_search` |"), 1)

    def test_leaves_out_a_deprecated_alias(self):
        page = render(DIRECT, [tool("screenshot_url", description="Deprecated alias of extole_web_snapshot.")], {})
        self.assertNotIn("screenshot_url", page)

    def test_an_uncategorized_tool_stops_the_run(self):
        with self.assertRaises(UncategorizedTool):
            render(DIRECT, [tool("extole_brand_new_thing")], {})

    def test_an_internal_term_stops_the_run(self):
        with self.assertRaises(InternalTermInDescription):
            render(DIRECT, [tool("extole_campaign_list", description="Post results to a Jira ticket.")], {})

    def test_a_campaign_version_reads_as_flow_builder(self):
        page = render(DIRECT, [tool("extole_campaign_lint_skill", description="Lint a V10 campaign.", tool_type="skill")], {})
        self.assertIn("Lint a Flow Builder campaign.", page)


if __name__ == "__main__":
    unittest.main()
