"""Reads Claude Code's session transcript for the hooks."""
import json


def rows(transcript, skill):
    needle = skill.encode()
    with open(transcript, "rb") as f:
        for line in f:
            if needle not in line or (b'"Skill"' not in line and b"<command-name>" not in line):
                continue
            try:
                yield json.loads(line)
            except ValueError:
                continue


def skill_calls(row, skill):
    blocks = []
    if row.get("type") == "assistant":
        content = (row.get("message") or {}).get("content")
        if isinstance(content, list):
            blocks = [b for b in content if isinstance(b, dict) and b.get("type") == "tool_use"]
    elif row.get("type") == "call-started":
        # Claude Code can write an assistant row minutes late, but writes this one as the call starts.
        blocks = [row]
    inputs = [b.get("input") or {} for b in blocks if b.get("name") == "Skill"]
    return [i for i in inputs if i.get("skill") in (skill, f"cadgentic:{skill}")]
