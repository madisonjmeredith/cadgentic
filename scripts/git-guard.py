#!/usr/bin/env python3
"""PreToolUse guard that keeps commits, pull requests, and issues going through cadgentic's skills."""
import functools
import json
import os
import re
import shlex
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
PLUGIN_JSON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".claude-plugin", "plugin.json")

PUNCT = "();<>|&\n"
GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix"}
WRAPPERS = {"command", "exec", "nohup", "time", "builtin",
            "if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "fi", "done", "esac"}
SHELLS = {"bash", "sh", "zsh"}
ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
VAR = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")
BITBUCKET_PR = re.compile(r"^mcp__.+__(create|merge|approve)BitbucketRepoPullRequest$")


@functools.lru_cache(maxsize=None)
def defaults():
    with open(PLUGIN_JSON, encoding="utf-8") as f:
        return {k: str(v.get("default", "")) for k, v in json.load(f)["userConfig"].items()}


def option(key):
    # Claude Code exports a plugin option only once the user saves it, so fall back to plugin.json.
    for name in (f"CLAUDE_PLUGIN_OPTION_{key.upper()}", f"CLAUDE_PLUGIN_OPTION_{key}"):
        if name in os.environ:
            return os.environ[name].strip()
    return defaults()[key]


def enforcing():
    return option("enforce_skills").lower() not in ("false", "0", "no", "off")


def marker(raw, skill):
    return re.search(r"CLAUDE_SKILL=" + re.escape(skill) + r"([^A-Za-z0-9_-]|$)", raw) is not None


def strip_heredocs(text):
    out, pending = [], []
    for line in text.split("\n"):
        if pending:
            delim, dash = pending[0]
            if (line.lstrip("\t") if dash else line) == delim:
                pending.pop(0)
            continue
        out.append(line)
        for m in HEREDOC.finditer(line):
            if line[max(0, m.start() - 1):m.start()] != "<":
                pending.append((m.group(3), m.group(1) == "-"))
    return "\n".join(out).replace("\\\n", " ")


def tokenize(text):
    text = strip_heredocs(text)
    try:
        lex = shlex.shlex(text, posix=True, punctuation_chars=PUNCT)
        lex.whitespace = " \t\r"
        lex.whitespace_split = True
        lex.commenters = ""
        return list(lex)
    except ValueError:
        return re.findall(r"[^\s;&|()<>'\"]+|[;&|()<>\n]+", text)


def expand(text, variables):
    known = {"HOME": HOME, **variables}
    return VAR.sub(lambda m: known.get(m.group(1) or m.group(2), m.group(0)), text)


def resolve(path, base, variables):
    """Return None when the path still holds a variable or substitution this command doesn't set."""
    path = expand(path, variables)
    if "$" in path or "`" in path:
        return None
    if path.startswith("~"):
        path = HOME + path[1:]
    if not os.path.isabs(path):
        path = os.path.join(base, path)
    return os.path.normpath(path)


def simple_commands(tokens, cwd, variables=None):
    out, words, stack = [], [], []
    variables = dict(variables or {})
    skip = False

    def flush():
        nonlocal cwd
        if words:
            cwd = handle(list(words), cwd, out, variables)
            words.clear()

    for tok in tokens:
        if skip:
            skip = False
            continue
        if tok and all(c in PUNCT for c in tok):
            if any(c in "<>" for c in tok) and not any(c in ";|\n()" for c in tok):
                skip = True
                continue
            flush()
            for c in tok:
                if c == "(":
                    stack.append(cwd)
                elif c == ")" and stack:
                    cwd = stack.pop()
            continue
        words.append(tok)
    flush()
    return out


def handle(words, cwd, out, variables):
    env, i = {}, 0
    while i < len(words):
        w = words[i]
        if ASSIGN.match(w):
            k, _, v = w.partition("=")
            env[k] = v
            i += 1
        elif w in WRAPPERS:
            i += 1
        elif w == "env":
            i += 1
            while i < len(words) and words[i].startswith("-"):
                i += 1
        else:
            break
    words = words[i:]
    if not words:
        variables.update({k: expand(v, variables) for k, v in env.items()})
        return cwd
    name = os.path.basename(words[0])
    if name in ("export", "readonly", "declare", "local"):
        for w in words[1:]:
            if ASSIGN.match(w):
                k, _, v = w.partition("=")
                variables[k] = expand(v, variables)
        return cwd
    if name in ("cd", "pushd"):
        args = [w for w in words[1:] if not w.startswith("-")]
        if not args:
            return cwd if len(words) > 1 else HOME
        return resolve(args[0], cwd, variables) or cwd
    if name in SHELLS:
        for j in range(1, len(words) - 1):
            w = words[j]
            if w == "-c" or (w.startswith("-") and not w.startswith("--") and "c" in w):
                out.extend(simple_commands(tokenize(words[j + 1]), cwd, variables))
                break
        return cwd
    if name == "eval":
        out.extend(simple_commands(tokenize(" ".join(words[1:])), cwd, variables))
        return cwd
    if name in ("git", "gh"):
        out.append((name, words[1:], cwd, dict(variables)))
    return cwd


def parse_git(args, cwd, variables):
    i, target = 0, cwd
    while i < len(args) and args[i].startswith("-") and args[i] != "--":
        opt = args[i]
        if opt in GIT_VALUE_OPTS and i + 1 < len(args):
            if opt == "-C":
                target = resolve(args[i + 1], target, variables) or target
            i += 2
        else:
            i += 1
    sub = args[i] if i < len(args) else ""
    return sub, args[i + 1:], target


def parse_gh(args):
    group = args[0] if args else ""
    j = 1
    while j < len(args) and args[j].startswith("-"):
        j += 2 if args[j] in ("-R", "--repo") else 1
    return group, (args[j] if j < len(args) else "")


@functools.lru_cache(maxsize=None)
def git(path, *args):
    import subprocess

    try:
        r = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def is_work(path):
    domain = option("work_email_domain").lower().lstrip("@")
    if not domain or git(path, "rev-parse", "--show-toplevel") is None:
        return False
    return (git(path, "config", "user.email") or "").lower().endswith("@" + domain)


@functools.lru_cache(maxsize=None)
def last_skill_time(transcript, skill):
    """Epoch seconds when the session last ran cadgentic:<skill> (or a skill named plain <skill>), or None."""
    names = {skill, f"cadgentic:{skill}"}
    typed = re.compile(r"<command-name>/(?:cadgentic:)?" + re.escape(skill) + r"</command-name>")
    needle = skill.encode()
    last = None
    with open(transcript, "rb") as f:
        for line in f:
            if needle not in line or (b'"Skill"' not in line and b"<command-name>" not in line):
                continue
            try:
                e = json.loads(line)
                when = datetime.strptime(e["timestamp"][:19], "%Y-%m-%dT%H:%M:%S")
            except (ValueError, KeyError, TypeError):
                continue
            content = (e.get("message") or {}).get("content")
            if e.get("type") == "assistant" and isinstance(content, list):
                ran = any(isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill"
                          and (b.get("input") or {}).get("skill") in names for b in content)
            else:
                ran = e.get("type") == "user" and isinstance(content, str) and typed.search(content) is not None
            if ran:
                last = when.replace(tzinfo=timezone.utc).timestamp()
    return last


def use_skill(blocked, skill, noun, does):
    return f"""{blocked}: {noun}s go through the `cadgentic:{skill}` skill.

Invoke it now with the Skill tool (skill: "cadgentic:{skill}"). It {does}. Don't hand-write the {noun}."""


COMMIT_SKILL = use_skill("A raw `git commit` is blocked", "commit", "commit",
                         "runs the simplify and comment passes and writes the message, trailers, and work-project rules"
                         ) + "\n\n`git commit --amend`, `--fixup`, and `--squash` aren't blocked."

COMMIT_STALE = """This commit carries the marker, but the `cadgentic:commit` skill hasn't run since HEAD was created, so it would inherit an earlier commit's judgments.

Invoke the skill again with the Skill tool (skill: "cadgentic:commit") for this commit. Every commit needs its own invocation; don't work around this."""

PR_DOES = "applies the title, base branch, reviewer, body, and trailer, and pushes the branch"
PR_SKILL = use_skill("A raw `gh pr create` is blocked on work projects", "pull-request", "pull request", PR_DOES)
BITBUCKET_PR_SKILL = use_skill("Creating a Bitbucket pull request directly is blocked", "pull-request", "pull request",
                               PR_DOES)

BITBUCKET_MERGE_MSG = """Merging or approving a pull request is blocked: cadgentic leaves every pull request open for a person to review and merge. Don't look for another way to do it; tell the user it's ready instead."""

ISSUE_SKILL = use_skill("A raw `gh issue create` is blocked", "issue", "issue",
                        "confirms the target repo, checks for duplicates, follows the repo's template and labels, "
                        "and files the issue")


def check_commit(args, target, raw, transcript, reasons):
    if git(target, "rev-parse", "--show-toplevel") is None:
        return

    if is_work(target):
        protected = [b.strip() for b in option("protected_branches").split(",") if b.strip()]
        branch = git(target, "rev-parse", "--abbrev-ref", "HEAD")
        if branch in protected:
            reasons.append(f"""Refusing to commit to the protected branch {branch} on a work project.

Create a branch first:
  git -C "{target}" switch -c feature/<name>""")

    if any(a == "--amend" or a.startswith("--fixup") or a.startswith("--squash") for a in args):
        return
    if not marker(raw, "commit"):
        reasons.append(COMMIT_SKILL)
        return
    if transcript is None:
        return
    ran = last_skill_time(transcript, "commit")
    head_ct = git(target, "log", "-1", "--format=%ct")
    if ran is None or (head_ct and ran <= int(head_ct)):
        reasons.append(COMMIT_STALE)


def check_bash(command, cwd, transcript):
    reasons = []
    for prog, args, here, variables in simple_commands(tokenize(command), cwd):
        if prog == "git":
            sub, rest, target = parse_git(args, here, variables)
            if sub == "commit":
                check_commit(rest, target, command, transcript, reasons)
            continue
        group, sub = parse_gh(args)
        if group == "issue" and sub in ("create", "new") and not marker(command, "issue"):
            reasons.append(ISSUE_SKILL)
        elif group == "pr" and sub in ("create", "new") and not marker(command, "pull-request") and is_work(here):
            reasons.append(PR_SKILL)
    return list(dict.fromkeys(reasons))


def check(data):
    tool = data.get("tool_name") or ""
    transcript = data.get("transcript_path") or ""
    if not os.access(transcript, os.R_OK):
        transcript = None
    bitbucket = BITBUCKET_PR.match(tool)
    if bitbucket and bitbucket.group(1) != "create":
        return [BITBUCKET_MERGE_MSG]
    if bitbucket:
        return [] if transcript is None or last_skill_time(transcript, "pull-request") else [BITBUCKET_PR_SKILL]
    command = (data.get("tool_input") or {}).get("command") or ""
    if "git" not in command and "gh" not in command:
        return []
    return check_bash(command, data.get("cwd") or os.getcwd(), transcript)


def main():
    if not enforcing():
        return
    reasons = check(json.load(sys.stdin))
    if reasons:
        json.dump({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "\n\n".join(reasons),
        }}, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # fail open so a bug here never blocks every Bash command
        print(f"cadgentic git-guard: {e!r}", file=sys.stderr)
        sys.exit(1)
