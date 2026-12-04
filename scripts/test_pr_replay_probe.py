#!/usr/bin/env python3
"""Tests that the author's replay probe asks the preview the same F12 question as the docs judge."""

from __future__ import annotations

import json
import shlex
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pr_floor
from replay_probe import filesystem_command

STRINGS = ["7 days", "Go Live (Scheduled).", "costs $50 to $100", "the advocate's reward"]


def judge_command(string: str) -> str:
    sent: list[dict] = []

    def urlopen(request, timeout):
        sent.append(json.loads(request.data))
        return mock.Mock(read=lambda: json.dumps({"result": {"content": []}}).encode())

    with mock.patch.object(pr_floor.urllib.request, "urlopen", urlopen):
        pr_floor.mcp_rg_pages("extole-example.mintlify.site", string)
    return sent[0]["params"]["arguments"]["command"]


class PreviewReplyTest(unittest.TestCase):
    def probe_with_reply(self, body: bytes):
        with mock.patch.object(pr_floor.urllib.request, "urlopen", lambda request, timeout: mock.Mock(read=lambda: body)):
            return pr_floor.mcp_rg_pages("extole-example.mintlify.site", STRINGS[0])

    def test_an_empty_reply_is_a_preview_failure(self):
        with self.assertRaisesRegex(OSError, "not JSON"):
            self.probe_with_reply(b"")

    def test_an_error_page_is_a_preview_failure(self):
        with self.assertRaisesRegex(OSError, "not JSON"):
            self.probe_with_reply(b"<html>Internal Server Error</html>")

    def test_a_reply_that_names_pages_returns_them(self):
        reply = json.dumps({"result": {"content": [{"text": "/guides/a.mdx\nno match"}]}}).encode()
        self.assertEqual(self.probe_with_reply(reply), ["/guides/a.mdx"])


class FilesystemCommandTest(unittest.TestCase):
    def test_matches_the_string_as_fixed_text_without_case(self):
        for string in STRINGS:
            with self.subTest(string=string):
                self.assertEqual(shlex.split(filesystem_command(string)), ["rg", "-ilF", string, "/"])

    def test_uses_the_judge_flags(self):
        for string in STRINGS:
            with self.subTest(string=string):
                probe_flags = shlex.split(filesystem_command(string))[:2]
                judge_flags = shlex.split(judge_command(string))[:2]
                self.assertEqual(probe_flags, judge_flags)


if __name__ == "__main__":
    unittest.main()
