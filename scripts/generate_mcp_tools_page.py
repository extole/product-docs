#!/usr/bin/env python3
"""Write the Extole MCP server's Available Tools page.

The page lists what an MCP client can reach at https://mcp.extole.com: the
tools the connection lists directly, and every tool it finds with
`extole_tool_search` and runs through a call tool, grouped by category, with
whether each directly listed tool only reads, the lowest agent mode each tool runs in,
and the call tool that runs each tool that search reaches.

The tools, their descriptions, tags and levels come from the catalog the
MCP server reads. For a directly listed tool, the read-only mark is the
`readOnlyHint` the MCP server itself sends in `tools/list`, which is what an
MCP client acts on; a tool the server sends no annotation for falls back to
the catalog's `read_only` tag, as every other tool does.

A tool whose name fits no category, or whose description names an internal
system or a campaign version, stops the run. It gets a category or a
description override here, on purpose, rather than a guessed one.

Usage:
  EXTOLE_CATALOG_TOKEN=<token> python3 scripts/generate_mcp_tools_page.py

The token is an Extole access token that both the catalog and the MCP server
accept.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

CATALOG_URL = "https://catalog.extole.com"
MCP_URL = "https://mcp.extole.com/"
MCP_PROTOCOL_VERSION = "2025-06-18"
DIRECT_TOOLSET = "mcp_platform"
PAGE_PATH = Path("technical/extole-ai-tools/extole-mcp-server/available-tools.mdx")

CATEGORIES = (
    ("Account and Programs", ("extole_client_", "extole_user_", "extole_programs", "extole_domains")),
    ("Campaigns", ("extole_campaign_",)),
    ("Components", ("extole_component_",)),
    ("People", ("extole_person_",)),
    ("Rewards", ("extole_reward_",)),
    ("Reports", ("extole_report_",)),
    ("Extole API", ("extole_rest_",)),
    ("Documentation", ("extole_docs_",)),
    ("Test Emails", ("extole_test_email_",)),
    ("Support and Feedback", ("extole_ticket_", "extole_intercom_", "extole_feedback_", "extole_notification_")),
    ("Web and Files", ("extole_web_", "extole_asset_", "generate_image")),
    ("Platform Status", ("extole_status_",)),
    ("Conversation", ("extole_agent_", "extole_conversation_", "extole_tool_result", "extole_time_", "extole_python_")),
)
INVESTIGATIONS = "Investigations"
SKILLS = "Skills"

CALL_TOOL_PREFIX = "extole_tool_call_"
CALL_TOOLS = {"ASK": "read", "BUILD": "write_safe", "FULL_ACCESS": "write"}
AGENT_MODE_LABELS = {"ASK": "Ask", "BUILD": "Build", "FULL_ACCESS": "Full access"}
AGENT_MODE_ORDER = tuple(AGENT_MODE_LABELS)

AGENT_MODE_OVERRIDES = {"extole_tool_call": "The mode of the tool it calls"}

INTERNAL_TERMS = re.compile(r"\b(langfuse|jira|confluence|slack|beep boop|ENG|PROD|v8|v9|v10)\b", re.IGNORECASE)

DESCRIPTION_OVERRIDES = {
    "extole_tool_call": (
        "Run a tool that `extole_tool_search` returned. Prefer the call tool that the search result names."
    ),
    "extole_feedback_ticket_create": "Send Extole a report of a bug in the platform, or a suggestion to improve it.",
    "extole_runbook_functional_review": "Run a doc-driven functional review on one live program.",
    "extole_runbook_duplicate_action_by_action_id_skill": "Investigate `duplicate_action_by_action_id` alerts.",
    "extole_runbook_duplicate_action_by_partner_id_skill": "Investigate `duplicate_action_by_partner_id` alerts.",
    "extole_runbook_incentivize_status_update_failed_skill": "Investigate `incentivize_status_update_failed` alerts.",
    "extole_runbook_prehandler_alerts_skill": (
        "Investigate `prehandler_execution_failure` and `prehandler_action_execution_failure` alerts."
    ),
}


class UncategorizedTool(Exception):
    pass


class InternalTermInDescription(Exception):
    pass


def fetch_tools(toolset: str, token: str) -> list[dict]:
    url = f"{CATALOG_URL}/tools?{urllib.parse.urlencode({'toolset': toolset})}"
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def fetch_callable_toolset_name(token: str) -> str:
    request = urllib.request.Request(
        f"{CATALOG_URL}/toolsets/{DIRECT_TOOLSET}", headers={"Authorization": f"Bearer {token}"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)["callableToolsetName"]


def mcp_request(token: str, payload: dict, session: str | None) -> tuple[str | None, dict | None]:
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session:
        headers["Mcp-Session-Id"] = session
    request = urllib.request.Request(MCP_URL, data=json.dumps(payload).encode(), headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read().decode()
        session_header = response.headers.get("Mcp-Session-Id")
    if "id" not in payload:
        return session_header, None
    data_lines = [line[len("data:"):] for line in body.splitlines() if line.startswith("data:")]
    message = json.loads("".join(data_lines) if data_lines else body)
    if "error" in message:
        raise RuntimeError(f"MCP {payload['method']} failed: {message['error']}")
    return session_header, message["result"]


def fetch_read_only_hints(token: str) -> dict[str, bool]:
    session, _ = mcp_request(
        token,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "product-docs-tools-page", "version": "1"},
            },
        },
        None,
    )
    mcp_request(token, {"jsonrpc": "2.0", "method": "notifications/initialized"}, session)
    _, result = mcp_request(token, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, session)
    return {
        tool["name"]: tool["annotations"]["readOnlyHint"]
        for tool in result["tools"]
        if tool.get("annotations") and "readOnlyHint" in tool["annotations"]
    }


def first_sentence(description: str) -> str:
    flattened = " ".join(description.split())
    match = re.search(r"(?<!e\.g)(?<!i\.e)(?<! vs)[.!?](?=\s|$)", flattened)
    sentence = flattened[: match.end()] if match else flattened
    clause = re.split(r" — |: ", sentence, maxsplit=1)
    if len(clause) == 2:
        return clause[0].rstrip(" ,;") + "."
    return sentence


def mdx_text(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("{", "\\{")
        .replace("}", "\\}")
        .replace("$", "\\$")
    )


def description_cell(text: str) -> str:
    parts = text.split("`")
    if len(parts) % 2 == 0:
        return mdx_text(text.replace("`", ""))
    return "".join(
        f"`{part.replace('|', chr(92) + '|')}`" if index % 2 else mdx_text(part) for index, part in enumerate(parts)
    )


def is_deprecated(tool: dict) -> bool:
    return tool["description"].lstrip().lower().startswith("deprecated")


def is_read_only(tool: dict, read_only_hints: dict[str, bool]) -> bool:
    return read_only_hints.get(tool["name"], "read_only" in tool["tags"])


def agent_mode(tool: dict) -> str:
    if tool["name"] in AGENT_MODE_OVERRIDES:
        return AGENT_MODE_OVERRIDES[tool["name"]]
    modes = sorted(set(tool["policy"]["minimumAgentMode"]), key=AGENT_MODE_ORDER.index)
    if len(modes) == 1:
        return AGENT_MODE_LABELS[modes[0]]
    return f"{AGENT_MODE_LABELS[modes[0]]} to {AGENT_MODE_LABELS[modes[-1]]}, by request"


def call_tool(tool: dict) -> str:
    modes = sorted(set(tool["policy"]["minimumAgentMode"]), key=AGENT_MODE_ORDER.index)
    if len(modes) == 1:
        return f"`{CALL_TOOLS[modes[0]]}`"
    return f"`{CALL_TOOLS[modes[0]]}` to `{CALL_TOOLS[modes[-1]]}`, by request"


def category(tool: dict) -> str:
    if tool["toolType"] == "skill":
        return SKILLS
    if tool["toolType"] == "subagent":
        return INVESTIGATIONS
    for name, prefixes in CATEGORIES:
        if tool["name"].startswith(prefixes):
            return name
    raise UncategorizedTool(tool["name"])


def description(tool: dict) -> str:
    if tool["name"] in DESCRIPTION_OVERRIDES:
        return DESCRIPTION_OVERRIDES[tool["name"]]
    sentence = re.sub(r"\b[Vv]10\b", "Flow Builder", first_sentence(tool["description"]))
    return sentence if sentence.endswith((".", "!", "?")) else sentence + "."


def internal_term_findings(tools: list[dict]) -> list[str]:
    return [
        f"{tool['name']}: {description(tool)}" for tool in tools if INTERNAL_TERMS.search(description(tool))
    ]


def direct_table(tools: list[dict], read_only_hints: dict[str, bool]) -> list[str]:
    rows = [
        "| Tool name | Description | Read only | Agent mode |",
        "| --------- | ----------- | --------- | ---------- |",
    ]
    for tool in sorted(tools, key=lambda tool: tool["name"]):
        read_only = "✅" if is_read_only(tool, read_only_hints) else ""
        rows.append(f"| `{tool['name']}` | {description_cell(description(tool))} | {read_only} | {agent_mode(tool)} |")
    return rows


def table(tools: list[dict]) -> list[str]:
    rows = [
        "| Tool name | Description | Agent mode | Call tool |",
        "| --------- | ----------- | ---------- | --------- |",
    ]
    for tool in sorted(tools, key=lambda tool: tool["name"]):
        rows.append(
            f"| `{tool['name']}` | {description_cell(description(tool))} | {agent_mode(tool)} | {call_tool(tool)} |"
        )
    return rows


def render(direct: list[dict], callable_tools: list[dict], read_only_hints: dict[str, bool]) -> str:
    direct_names = {tool["name"] for tool in direct}
    listed = [tool for tool in callable_tools if tool["name"] not in direct_names and not is_deprecated(tool)]
    findings = internal_term_findings(direct + listed)
    if findings:
        raise InternalTermInDescription("\n  " + "\n  ".join(findings))
    by_category: dict[str, list[dict]] = {}
    for tool in listed:
        by_category.setdefault(category(tool), []).append(tool)
    order = [name for name, _ in CATEGORIES] + [INVESTIGATIONS, SKILLS]

    lines = [
        "---",
        'title: "Available Tools"',
        'description: "Every tool the Extole MCP server offers your AI tool, grouped by category, with the agent mode it needs and the call tool that runs it."',
        "---",
        "",
        "{/* Generated by scripts/generate_mcp_tools_page.py. Edit the script, not this page. */}",
        "",
        "# Overview",
        "",
        "The Extole MCP server at `https://mcp.extole.com` gives your AI tool a small set of tools directly,",
        "and reaches many more tools and skills through `extole_tool_search`.",
        "Your AI tool searches for the tool that fits your request. Each search result names the call tool that",
        "runs it:",
        "",
        "- `extole_tool_call_read` runs a call that only reads data.",
        "- `extole_tool_call_write_safe` runs a call that changes a draft, or creates a report, a file or a ticket.",
        "- `extole_tool_call_write` runs a call that publishes, deletes, issues rewards, administers the account,",
        "  or changes something that is live.",
        "",
        "A tool whose search result names no call tool cannot run through the MCP server.",
        "",
        "Most AI tools let you choose, for each tool, whether to ask you before they use it. With three call tools,",
        "you can allow reads and still be asked before a change.",
        "",
        "The tables below list the tools your AI tool can reach, grouped by category. Extole adds tools often,",
        "so search returns the current set.",
        "",
        "Every tool runs under your own Extole permissions, in the client you select with `extole_client_select`.",
        "",
        "Use the columns to understand how each tool behaves:",
        "",
        "- **Read only**: the tool only reads data and does not change your Extole account.",
        "- **Call tool**: the call tool that runs the tool when your AI tool connects over MCP, without the",
        f"  `{CALL_TOOL_PREFIX}` at the start of its name. `write_safe` means `{CALL_TOOL_PREFIX}write_safe`.",
        "- **Agent mode**: the lowest agent mode that Extole Chat, or another of Extole's own agents, needs before",
        "  the tool runs. **Ask** reads data, **Build** also creates reports, files and tickets and changes drafts,",
        "  and **Full access** also publishes, issues rewards, and administers the account. A tool that calls the",
        "  Extole API needs the mode of the API request it sends.",
        "",
        "## Tools Your AI Tool Sees Directly",
        "",
        "These tools appear in your AI tool's tool list as soon as it connects.",
        "",
        *direct_table(direct, read_only_hints),
    ]
    for name in order:
        tools = by_category.get(name)
        if not tools:
            continue
        lines += ["", f"## {name}", ""]
        if name == INVESTIGATIONS:
            lines += ["Each of these tools runs a guided investigation and returns its findings.", ""]
        if name == SKILLS:
            lines += [
                "A skill is a written procedure for one kind of task. Your AI tool calls the skill to load the",
                "procedure, then follows it with the tools above.",
                "",
            ]
        lines += table(tools)
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=PAGE_PATH)
    arguments = parser.parse_args()
    token = os.environ.get("EXTOLE_CATALOG_TOKEN")
    if not token:
        parser.error("set EXTOLE_CATALOG_TOKEN")

    direct = fetch_tools(DIRECT_TOOLSET, token)
    callable_tools = fetch_tools(fetch_callable_toolset_name(token), token)
    read_only_hints = fetch_read_only_hints(token)
    try:
        page = render(direct, callable_tools, read_only_hints)
    except (UncategorizedTool, InternalTermInDescription) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 1
    arguments.output.write_text(page)
    print(f"wrote {arguments.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
