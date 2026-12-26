#!/usr/bin/env python3
"""Tests that the author's replay probe asks the preview the same F12 question as the docs judge."""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
import sys
import tempfile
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

    def test_a_reply_that_is_not_an_object_is_a_preview_failure(self):
        for body in (b"null", b"[]"):
            with self.subTest(body=body), self.assertRaisesRegex(OSError, "not a JSON object"):
                self.probe_with_reply(body)

    def test_a_reply_that_names_pages_returns_them(self):
        reply = json.dumps({"result": {"content": [{"text": "/guides/a.mdx\nno match"}]}}).encode()
        self.assertEqual(self.probe_with_reply(reply), ["/guides/a.mdx"])


class FilesystemCommandTest(unittest.TestCase):
    def test_matches_fixed_text_with_the_original_case(self):
        for string in STRINGS:
            with self.subTest(string=string):
                self.assertEqual(shlex.split(filesystem_command(string)), ["rg", "-lF", string, "/"])

    def test_author_and_judge_send_the_same_command(self):
        for string in STRINGS:
            with self.subTest(string=string):
                self.assertEqual(filesystem_command(string), judge_command(string))

    @unittest.skipUnless(shutil.which("rg"), "requires ripgrep")
    def test_date_pattern_correction_does_not_hide_a_stale_copy(self):
        prefix = 'ACH_Event_Date=event.eventTime; hidden(45_Days_Offset)=DATE_FORMAT(ACH_Event_Date, format:'
        old = prefix + '"YYYY-MM-dd\'T\'hh:mm:ss")'
        new = prefix + '"yyyy-MM-dd\'T\'HH:mm:ss")'
        files = [{"filename": "guides/report.mdx", "patch": f"-{old}\n+{new}"}]
        [deleted] = pr_floor.deleted_sentences(files)
        command = shlex.split(judge_command(deleted))
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "report.mdx").write_text(new)
            command[-1] = directory
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)
            stale = Path(directory) / "another.mdx"
            stale.write_text(old)
            self.assertEqual(subprocess.check_output(command, text=True).splitlines(), [str(stale)])


if __name__ == "__main__":
    unittest.main()
