"""Hold the judge's suggested wording until the private source check reads it (RUBRIC v2, "Suggested wording").

A send-back that hands the author a sentence to paste is a product claim the judge wrote. The judge
has no source access, so the claim goes to the source check before any review carries it:

1. The judge lists its wording in `suggestions`. A quoted sentence in a `send_back` item that is
   not the author's own text (the diff, the pull request body, or a line a commit on the branch
   added) counts as a suggestion too, so wording cannot slip past the list.
2. When the source check has not read wording for this commit, the judge's comment carries the
   suggestions in a `docs-judge-suggestions` block, and the review waits.
3. extole/tech's `docs-claim-verify` reads that block, settles each sentence from source, adds a
   `suggestions` result to its own comment, and runs the judge again.
4. The review then carries only wording the check `verified`. Every other suggested sentence is
   withheld, and so is new wording the model writes on that second run: one read per commit.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass

import source_check

BLOCK = "<!-- docs-judge-suggestions\n{payload}\n-->"
QUOTED = re.compile(r"\"([^\"\n]+)\"|“([^”\n]+)”")
PAGE_PREFIX = re.compile(r"^((?:guides|product|technical|news|runbooks)/\S+\.mdx)")
MIN_WORDING_CHARACTERS = 20
MAX_SUGGESTIONS = 20
MAX_WORDING_CHARACTERS = source_check.MAX_SENTENCE_CHARACTERS
WITHHELD = "(suggested wording withheld: the source check did not verify it)"


@dataclass
class Settled:
    send_back: list[str]
    verified: list[dict]
    pending: list[dict]
    withheld: int


def normalized(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*_`>\"“”]", "", text)).strip().lower()


def diff_text(pull: dict) -> str:
    lines = []
    for entry in pull.get("files") or []:
        for line in (entry.get("patch") or "").splitlines():
            if line.startswith(("+++", "---", "@@")):
                continue
            lines.append(line[1:])
    return normalized("\n".join(lines))


def added_lines(patch: str) -> list[str]:
    return [line[1:] for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++")]


def added_text(pull: dict) -> str:
    lines = [line for entry in pull.get("files") or [] for line in added_lines(entry.get("patch") or "")]
    return normalized("\n".join(lines))


def authored_text(pull: dict) -> str:
    history = "\n".join(added_lines(pull.get("commit_history_patch") or ""))
    return "\n".join([diff_text(pull), normalized(pull.get("body") or ""), normalized(history)])


def quoted_spans(item: str) -> list[str]:
    spans = [first or second for first, second in QUOTED.findall(item)]
    return [span for span in spans if len(normalized(span)) >= MIN_WORDING_CHARACTERS and " " in span.strip()]


def quoted_wording(item: str, in_diff: str) -> list[str]:
    return [span for span in quoted_spans(item) if normalized(span) not in in_diff]


def suggestion(page: str, replaces: str, wording: str) -> dict:
    return {"page": page[:200], "replaces": replaces[:MAX_WORDING_CHARACTERS], "wording": " ".join(wording.split())[:MAX_WORDING_CHARACTERS]}


def collect(model_suggestions: list[dict], send_back: list[str], in_diff: str) -> list[dict]:
    found = [
        suggestion(str(entry.get("page") or ""), str(entry.get("replaces") or ""), str(entry.get("wording") or ""))
        for entry in model_suggestions if isinstance(entry, dict) and str(entry.get("wording") or "").strip()
    ]
    for item in send_back:
        page = PAGE_PREFIX.match(item)
        for wording in quoted_wording(item, in_diff):
            found.append(suggestion(page.group(1) if page else "", "", wording))
    unique, seen = [], set()
    for entry in found:
        key = normalized(entry["wording"])
        if key and key not in seen:
            seen.add(key)
            unique.append(entry)
    return unique[:MAX_SUGGESTIONS]


def results_by_wording(check: source_check.SourceCheck | None) -> dict[str, dict] | None:
    """None when the source check has not read suggested wording for this commit."""
    if check is None or check.suggestions is None:
        return None
    return {normalized(result["wording"]): result for result in check.suggestions}


def settle(
    model_suggestions: list[dict],
    send_back: list[str],
    pull: dict,
    check: source_check.SourceCheck | None,
    carried: Sequence[str] = (),
    known_sentences: Sequence[str] = (),
) -> Settled:
    written_by_author = "\n".join([authored_text(pull), *(normalized(sentence) for sentence in known_sentences)])
    new_items = [item for item in send_back if item not in carried]
    suggestions = collect(model_suggestions, new_items, written_by_author)
    results = results_by_wording(check)
    if results is None and check is not None and not check.failed and suggestions:
        return Settled(send_back=send_back, verified=[], pending=suggestions, withheld=0)
    checked = results or {}
    verified = [
        {**entry, "repository": checked[normalized(entry["wording"])]["repository"]}
        for entry in suggestions
        if checked.get(normalized(entry["wording"]), {}).get("status") == "verified"
    ]
    verified_keys = {normalized(entry["wording"]) for entry in verified}

    def keep_verified_only(item: str) -> str:
        if item in carried:
            return item
        for wording in quoted_wording(item, written_by_author):
            if normalized(wording) not in verified_keys:
                item = item.replace(f"\"{wording}\"", WITHHELD).replace(f"“{wording}”", WITHHELD)
        return item

    return Settled(
        send_back=[keep_verified_only(item) for item in send_back],
        verified=verified,
        pending=[],
        withheld=len(suggestions) - len(verified),
    )


def render_context(check: source_check.SourceCheck | None) -> str:
    if check is None or check.suggestions is None:
        return (
            "SUGGESTED WORDING: not read yet for this commit. Put every sentence you want the author to paste in "
            "`suggestions`. The source check reads it before the review is posted."
        )
    lines = [
        "SUGGESTED WORDING. The source check has read the wording you suggested for this commit, and reads none again. "
        "Trust only each row's status and repository. The review keeps only `verified` wording, and withholds any new "
        "wording, so suggest only a verified row again, and otherwise name the defect without new wording.",
    ]
    lines += [
        f"- status={result['status']} repository={result['repository'] or 'none'} wording={json.dumps(result['wording'], ensure_ascii=False)}"
        for result in check.suggestions
    ]
    return "\n".join(lines)


def block(head: str, pending: list[dict]) -> str:
    payload = json.dumps({"head": head, "suggestions": pending}, ensure_ascii=False).replace("--", "-\\u002d")
    return BLOCK.format(payload=payload)


def review_lines(verified: list[dict]) -> list[str]:
    if not verified:
        return []
    lines = ["", "Wording the source check verified for this commit:", ""]
    for entry in verified:
        where = f"In `{entry['page']}`, " if entry["page"] else ""
        replaces = f"for \"{entry['replaces']}\" " if entry["replaces"] else ""
        lines.append(f"- {where}{replaces}use \"{entry['wording']}\" (verified in {entry['repository'] or 'source'})")
    return lines
