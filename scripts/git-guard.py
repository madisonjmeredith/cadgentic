#!/usr/bin/env python3
"""PreToolUse guard that keeps commits, pull requests, issues, and theme merges going through Cadgentic's skills
and work projects' changes off their protected branches."""
import functools
import json
import os
import re
import shlex
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_JSON = os.path.join(ROOT, ".claude-plugin", "plugin.json")
THEME_SYNC = os.path.join(ROOT, "skills", "theme-sync", "theme-sync")
THEME_FILES = ("shopify.theme.toml", os.path.join(".github", "workflows", "deploy.yml"))

PUNCT = "();<>|&\n"
GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix"}
WRAPPERS = {"command", "exec", "nohup", "time", "builtin",
            "if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "fi", "done", "esac"}
SHELLS = {"bash", "sh", "zsh"}
ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
VAR = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")
BITBUCKET_PR = re.compile(r"^mcp__.+__(create|merge|approve)BitbucketRepoPullRequest$")
DEPLOYERS = ("go-live", "deploy-for-review", "resolve")
MERGE_VALUE_OPTS = {"-m", "-F", "-s", "-X", "--message", "--file", "--strategy", "--strategy-option", "--into-name"}
PUSH_VALUE_OPTS = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}
WRITES = {"merge": "merge into", "pull": "pull into", "cherry-pick": "cherry-pick onto",
          "revert": "revert a commit on", "am": "apply patches to"}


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


def approves(args):
    return any(a in ("-a", "--approve") or a.startswith("--approve=") for a in args)


def positional(args, value_opts):
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
        elif a in value_opts:
            skip = True
        elif not a.startswith("-"):
            out.append(a)
    return out


def run(cwd, *argv, timeout=5):
    import subprocess

    try:
        return subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None


@functools.lru_cache(maxsize=None)
def git(path, *args):
    r = run(None, "git", "-C", path, *args)
    return r.stdout.strip() if r and r.returncode == 0 else None


def current_branch(top, checked_out):
    for target, branch, created in reversed(checked_out):
        if git(target, "rev-parse", "--show-toplevel") == top and (
                created or git(top, "for-each-ref", "--count=1", f"refs/heads/{branch}", f"refs/remotes/*/{branch}")):
            return branch
    return git(top, "rev-parse", "--abbrev-ref", "HEAD")


def theme_repo(path):
    top = git(path, "rev-parse", "--show-toplevel")
    if top and all(os.path.isfile(os.path.join(top, f)) for f in THEME_FILES):
        return top
    return None


@functools.lru_cache(maxsize=None)
def is_deploy_branch(top, branch):
    r = run(top, THEME_SYNC, "is-deploy-branch", branch, timeout=10)
    return branch == "main" if r is None else r.returncode == 0


def is_work(path):
    domain = option("work_email_domain").lower().lstrip("@")
    if not domain or git(path, "rev-parse", "--show-toplevel") is None:
        return False
    return (git(path, "config", "user.email") or "").lower().endswith("@" + domain)


def protected_names():
    return [b.strip() for b in option("protected_branches").split(",") if b.strip()]


def protected(path):
    return protected_names() if is_work(path) else []


def own_copy(top, ref, branch):
    """True when ref names branch itself or a remote's copy of it."""
    if ref.removeprefix("refs/heads/") == branch:
        return True
    remote, _, name = ref.removeprefix("refs/remotes/").partition("/")
    return name == branch and remote in (git(top, "remote") or "").split()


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


def deploying(raw, transcript):
    """True when the command comes from a skill that lands work on a protected branch on purpose."""
    return any(marker(raw, s) and (transcript is None or last_skill_time(transcript, s)) for s in DEPLOYERS)


def protected_msg(what, branch, then=""):
    msg = f"Refusing to {what} the protected branch {branch} on a work project. Work reaches {branch} through a pull request."
    return f"{msg}\n\n{then}" if then else msg


def new_branch(target):
    return f"""Create a branch first:
  git -C "{target}" switch -c feature/<name>"""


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

MERGE_MSG = """Merging or approving a pull request is blocked: Cadgentic leaves every pull request open for a person to review and merge. Don't look for another way to do it; tell the user it's ready instead."""

THEME_SYNC_HOW = """Invoke the `cadgentic:theme-sync` skill instead (skill: "cadgentic:theme-sync", args: "<deploy-branch> --merge <branch>"). It pulls the theme the branch deploys to, commits what came down, then merges. It never pushes: read what it reports, then push.

If it refuses, do what its message says. Don't bring the branch in another way (a cherry-pick, a rebase, a reset, or a merge on GitHub)."""

PR_MERGE_MSG = f"""A `gh pr merge` is blocked on a Shopify theme repo. GitHub merges on its side, where nothing pulls the theme first, so the deploy would write over changes made in the theme editor that aren't in git.

{THEME_SYNC_HOW}"""

ISSUE_SKILL = use_skill("A raw `gh issue create` is blocked", "issue", "issue",
                        "confirms the target repo, checks for duplicates, follows the repo's template and labels, "
                        "and files the issue")


def check_commit(args, target, raw, transcript, checked_out, reasons):
    top = git(target, "rev-parse", "--show-toplevel")
    if top is None:
        return

    branches = protected(target)
    if branches:
        branch = current_branch(top, checked_out)
        if branch in branches:
            reasons.append(protected_msg("commit to", branch, new_branch(target)))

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


def check_into_deploy_branch(kind, args, target, checked_out, reasons):
    pulled = None
    if kind == "pull":
        refs = positional(args, MERGE_VALUE_OPTS)
        if len(refs) < 2:
            return False
        pulled = refs[1].removeprefix("refs/heads/")
    top = theme_repo(target)
    if top is None:
        return False
    receiving = current_branch(top, checked_out)
    if not receiving or pulled == receiving or not is_deploy_branch(top, receiving):
        return False
    what = f"Pulling {pulled} into {receiving}" if pulled else f"Merging into {receiving}"
    reasons.append(f"""{what} is blocked: {receiving} is a deploy branch on this Shopify theme repo. A push to it writes over the theme, so changes made in the theme editor that aren't in git would be lost.

{THEME_SYNC_HOW}""")
    return True


def check_into_protected(sub, args, target, raw, transcript, checked_out, reasons):
    refs = positional(args, MERGE_VALUE_OPTS)
    if (sub == "merge" and not refs) or (sub == "pull" and len(refs) < 2):
        return
    branches = protected(target)
    if not branches:
        return
    top = git(target, "rev-parse", "--show-toplevel")
    branch = current_branch(top, checked_out)
    if branch not in branches:
        return
    if sub == "merge" and all(own_copy(top, ref, branch) for ref in refs):
        return
    if sub == "pull" and all(ref.removeprefix("refs/heads/") == branch for ref in refs[1:]):
        return
    if not deploying(raw, transcript):
        reasons.append(protected_msg(WRITES[sub], branch, new_branch(target)))


def check_push(args, target, raw, transcript, checked_out, reasons):
    shorts = "".join(a[1:] for a in args if re.fullmatch(r"-[A-Za-z]+", a) and not a.startswith("-o"))
    forced = "f" in shorts or any(a == "--force" or a.startswith("--force-with-lease") for a in args)
    names = protected_names()
    specs = positional(args, PUSH_VALUE_OPTS)[1:]
    if "d" in shorts or "--delete" in args:
        specs = [":" + s for s in specs]
    elif not specs:
        specs = names if any(a in ("--all", "--branches", "--mirror") for a in args) else ["HEAD"]
    pushes = []
    for spec in specs:
        src, colon, dst = spec.removeprefix("+").partition(":")
        pushes.append((src, dst if colon else src, spec.startswith("+")))
    if not any(d in ("HEAD", "@") or d.removeprefix("refs/heads/") in names for _, d, _ in pushes):
        return
    if not is_work(target):
        return
    top = git(target, "rev-parse", "--show-toplevel")
    current = current_branch(top, checked_out)

    for src, dst, plus in pushes:
        src, dst = (current if r in ("HEAD", "@") else r.removeprefix("refs/heads/") for r in (src, dst))
        if dst not in names:
            continue
        if not src or plus or forced:
            reasons.append(protected_msg("delete" if not src else "force push", dst))
        elif not own_copy(top, src, dst) and not deploying(raw, transcript):
            reasons.append(protected_msg(f"push {src} to", dst, "Push the branch under its own name and open one "
                                                                 "with the `cadgentic:pull-request` skill."))


def record_checkout(args, target, checked_out):
    for i, a in enumerate(args):
        if a == "--":
            return
        if a in ("-b", "-B", "-c", "-C", "--orphan") and i + 1 < len(args):
            checked_out.append((target, args[i + 1], True))
            return
        if not a.startswith("-"):
            checked_out.append((target, a, False))
            return


def check_bash(command, cwd, transcript):
    reasons, checked_out = [], []
    for prog, args, here, variables in simple_commands(tokenize(command), cwd):
        if prog == "git":
            sub, rest, target = parse_git(args, here, variables)
            if sub == "commit":
                check_commit(rest, target, command, transcript, checked_out, reasons)
            elif sub in WRITES and "--abort" not in rest and "--quit" not in rest:
                if sub not in ("merge", "pull") or not check_into_deploy_branch(sub, rest, target, checked_out, reasons):
                    check_into_protected(sub, rest, target, command, transcript, checked_out, reasons)
            elif sub == "push":
                check_push(rest, target, command, transcript, checked_out, reasons)
            elif sub in ("checkout", "switch"):
                record_checkout(rest, target, checked_out)
            continue
        group, sub = parse_gh(args)
        if group == "issue" and sub in ("create", "new") and not marker(command, "issue"):
            reasons.append(ISSUE_SKILL)
        elif group == "pr" and sub in ("create", "new") and not marker(command, "pull-request") and is_work(here):
            reasons.append(PR_SKILL)
        elif group == "pr" and sub == "merge" and theme_repo(here):
            reasons.append(PR_MERGE_MSG)
        elif group == "pr" and (sub == "merge" or (sub == "review" and approves(args))) and is_work(here):
            reasons.append(MERGE_MSG)
    return list(dict.fromkeys(reasons))


def check(data):
    tool = data.get("tool_name") or ""
    transcript = data.get("transcript_path") or ""
    if not os.access(transcript, os.R_OK):
        transcript = None
    bitbucket = BITBUCKET_PR.match(tool)
    if bitbucket and bitbucket.group(1) != "create":
        return [MERGE_MSG]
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
