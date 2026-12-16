#!/usr/bin/env python3
"""UserPromptSubmit hook that names the session after the issue or ticket key resolve is working on."""
import json
import os
import re
import sys
from urllib.parse import urlsplit

SKILLS = {"resolve", "cadgentic:resolve"}
TYPED = re.compile(r"^[ \t]*/(?:cadgentic:)?resolve(?!\S)[ \t]*(\S*)", re.M)
JIRA_KEY = r"[A-Z][A-Z0-9]+-[0-9]+"


def key(arg):
    if re.match(r"https?://", arg, re.I):
        path = urlsplit(arg).path
        if m := re.search(r"/browse/(" + JIRA_KEY + r")/?$", path, re.I):
            return m.group(1).upper()
        if m := re.search(r"/issues/([0-9]+)/?$", path):
            return "#" + m.group(1)
        return None
    if m := re.fullmatch(r"(?:[\w.-]+/[\w.-]+#|#)?([0-9]+)", arg):
        return "#" + m.group(1)
    if re.fullmatch(JIRA_KEY, arg, re.I):
        return arg.upper()
    return None


def last_skill_arg(transcript):
    arg = ""
    with open(transcript, "rb") as f:
        for line in f:
            if b'"Skill"' not in line or b"resolve" not in line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            content = (e.get("message") or {}).get("content")
            if e.get("type") != "assistant" or not isinstance(content, list):
                continue
            for b in content:
                if (isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill"
                        and (b.get("input") or {}).get("skill") in SKILLS):
                    arg = (str(b["input"].get("args") or "").split() or [""])[0]
    return arg


def title(data):
    if m := TYPED.search(data.get("prompt") or ""):
        return key(m.group(1))
    # Claude Code ignores sessionTitle from PreToolUse, so a Skill call is named on the next prompt.
    transcript = data.get("transcript_path") or ""
    if data.get("session_title") or not os.access(transcript, os.R_OK):
        return None
    return key(last_skill_arg(transcript))


def main():
    data = json.load(sys.stdin)
    if name := title(data):
        json.dump({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "sessionTitle": name}}, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # fail open so a bug here never holds up a prompt
        print(f"cadgentic session-title: {e!r}", file=sys.stderr)
        sys.exit(1)
