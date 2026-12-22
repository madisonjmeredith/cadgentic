import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "git-guard.py")
G, CM = "git", "commit"
M = "CLAUDE_SKILL=commit "
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
PAST = "2020-01-01T00:00:00.000Z"


def sh(cwd, *args):
    env = {**os.environ, "GIT_AUTHOR_DATE": "2021-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2021-01-01T00:00:00Z"}
    subprocess.run(args, cwd=cwd, env=env, check=True, capture_output=True)


def make_repo(path, email, branch):
    os.makedirs(path)
    sh(path, "git", "init", "-q", "-b", branch)
    sh(path, "git", "config", "user.email", email)
    sh(path, "git", "config", "user.name", "Test")
    sh(path, "git", "commit", "-q", "--allow-empty", "-m", "init")


def make_theme_repo(path, checked_out):
    make_repo(path, "dev@personal.test", "main")
    os.makedirs(os.path.join(path, ".github", "workflows"))
    with open(os.path.join(path, "shopify.theme.toml"), "w") as f:
        f.write('[environments.default]\nstore = "example.myshopify.com"\n')
    with open(os.path.join(path, ".github", "workflows", "deploy.yml"), "w") as f:
        f.write("name: Deploy\non:\n  push:\n    branches: [main, staging]\njobs: {}\n")
    sh(path, "git", "add", "-A")
    sh(path, "git", "commit", "-q", "-m", "theme")
    sh(path, "git", "branch", "staging")
    sh(path, "git", "branch", "feature/x")
    sh(path, "git", "checkout", "-q", checked_out)


class GitGuardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = cls.tmp.name
        cls.personal = os.path.join(root, "personal")
        cls.work_main = os.path.join(root, "work-main")
        cls.work_feature = os.path.join(root, "work-feature")
        cls.outside = os.path.join(root, "outside")
        cls.theme = os.path.join(root, "theme")
        cls.theme_feature = os.path.join(root, "theme-feature")
        make_repo(cls.personal, "dev@personal.test", "main")
        make_repo(cls.work_main, "dev@example.test", "main")
        sh(cls.work_main, "git", "branch", "feature/ABC-123")
        sh(cls.work_main, "git", "remote", "add", "origin", "https://example.test/owner/repo.git")
        sh(cls.work_main, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
        make_repo(cls.work_feature, "dev@example.test", "feature/ABC-123")
        sh(cls.work_feature, "git", "branch", "main")
        os.makedirs(cls.outside)
        make_theme_repo(cls.theme, "main")
        make_theme_repo(cls.theme_feature, "feature/x")

        def transcript(name, *entries):
            path = os.path.join(root, f"{name}.jsonl")
            with open(path, "w") as f:
                f.write(json.dumps({"type": "user", "message": {"content": "hi"}}) + "\n")
                for e in entries:
                    f.write(json.dumps(e) + "\n")
            return path

        def skill(name, ts):
            return {"type": "assistant", "timestamp": ts, "message": {"content": [
                {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": name}}]}}

        def started(name, ts):
            return {"type": "call-started", "timestamp": ts, "toolUseId": "t1", "name": "Skill", "input": {"skill": name}}

        def typed(name, ts):
            return {"type": "user", "timestamp": ts, "message": {
                "content": f"<command-message>{name}</command-message>\n<command-name>/{name}</command-name>"}}

        cls.none = transcript("none")
        cls.fresh = transcript("fresh", skill("cadgentic:commit", NOW))
        cls.fresh_plain = transcript("fresh-plain", skill("commit", NOW))
        cls.stale = transcript("stale", skill("cadgentic:commit", PAST))
        cls.typed = transcript("typed", typed("cadgentic:commit", NOW))
        cls.other_skill = transcript("other", skill("cadgentic:commit-message", NOW))
        cls.started = transcript("started", started("cadgentic:commit", NOW))
        cls.started_then_older = transcript("started-then-older", started("cadgentic:commit", NOW),
                                            skill("cadgentic:commit", PAST))
        cls.same_second = transcript("same-second", started("cadgentic:commit", "2021-01-01T00:00:00.500Z"))
        cls.started_stale = transcript("started-stale", started("cadgentic:commit", PAST))
        cls.garbled = os.path.join(root, "garbled.jsonl")
        with open(cls.garbled, "w") as f:
            f.write('{"type": "assistant", "message": {"content": "commit"\nnot json at all commit\n')
        cls.pr_skill = transcript("pr", skill("cadgentic:pull-request", PAST))
        cls.pr_typed = transcript("pr-typed", typed("cadgentic:pull-request", PAST))
        cls.go_live = transcript("go-live", typed("cadgentic:go-live", PAST))
        cls.deploy = transcript("deploy", skill("cadgentic:preview", PAST))
        cls.pr_started = transcript("pr-started", started("cadgentic:pull-request", PAST))
        cls.deploy_started = transcript("deploy-started", started("cadgentic:preview", PAST))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_guard(self, payload, raw_env=None, **options):
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_PLUGIN_OPTION_")}
        env["CLAUDE_PLUGIN_OPTION_WORK_EMAIL_DOMAIN"] = "example.test"
        env.update(raw_env or {})
        for k, v in options.items():
            name = f"CLAUDE_PLUGIN_OPTION_{k.upper()}"
            if v is None:
                env.pop(name, None)
            else:
                env[name] = v
        r = subprocess.run([sys.executable, GUARD], input=json.dumps(payload), capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        if not r.stdout.strip():
            return None
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"]

    def bash(self, cwd, command, transcript=None, **options):
        return self.run_guard({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd,
                               "transcript_path": transcript or self.none}, **options)

    def assertDenied(self, reason, fragment):
        self.assertIsNotNone(reason, "expected a deny")
        self.assertIn(fragment, reason)

    def test_commit_needs_the_marker(self):
        self.assertDenied(self.bash(self.personal, f"{G} {CM} -m x", self.fresh), "cadgentic:commit")
        self.assertIsNone(self.bash(self.personal, f"{M}{G} {CM} -m x", self.fresh))

    def test_commit_needs_a_fresh_skill_call(self):
        self.assertDenied(self.bash(self.personal, f"{M}{G} {CM} -m x", self.stale), "hasn't run since HEAD")
        self.assertDenied(self.bash(self.personal, f"{M}{G} {CM} -m x", self.started_stale), "hasn't run since HEAD")
        self.assertDenied(self.bash(self.personal, f"{M}{G} {CM} -m x", self.none), "hasn't run since HEAD")
        self.assertDenied(self.bash(self.personal, f"{M}{G} {CM} -m x", self.other_skill), "hasn't run since HEAD")
        self.assertDenied(self.bash(self.personal, f"{M}{G} {CM} -m x", self.garbled), "hasn't run since HEAD")

    def test_fresh_call_can_be_plain_namespaced_or_typed(self):
        for transcript in (self.fresh, self.fresh_plain, self.typed, self.started, self.started_then_older):
            self.assertIsNone(self.bash(self.personal, f"{M}{G} {CM} -m x", transcript), transcript)

    def test_a_call_in_the_second_head_was_made_is_fresh(self):
        self.assertIsNone(self.bash(self.personal, f"{M}{G} {CM} -m x", self.same_second))

    def test_unreadable_transcript_fails_open(self):
        self.assertIsNone(self.bash(self.personal, f"{M}{G} {CM} -m x", "/nonexistent.jsonl"))

    def test_amend_fixup_and_squash_pass(self):
        for flag in ("--amend -m x", "--fixup=abc123", "--squash=abc123"):
            self.assertIsNone(self.bash(self.personal, f"{G} {CM} {flag}"), flag)

    def test_commands_that_only_mention_commit_pass(self):
        self.assertIsNone(self.bash(self.personal, f"{G} log --oneline --grep {CM}"))
        self.assertIsNone(self.bash(self.personal, f"echo \"{G} {CM} later\" && {G} status"))
        self.assertIsNone(self.bash(self.personal, f"{G} {CM}-graph write"))
        self.assertIsNone(self.bash(self.outside, f"{G} {CM} -m x"))

    def test_heredoc_message_is_not_parsed_as_commands(self):
        command = f"{M}{G} {CM} -m \"$(cat <<'EOF'\nDon't {G} {CM} by hand\nEOF\n)\""
        self.assertIsNone(self.bash(self.personal, command, self.fresh))

    def test_commands_that_reach_a_repo_indirectly(self):
        p = self.personal
        self.assertDenied(self.bash(self.outside, f"cd {p} && {G} {CM} -m x", self.fresh), "cadgentic:commit")
        self.assertDenied(self.bash(self.outside, f"{G} -C {p} {CM} -m x", self.fresh), "cadgentic:commit")
        self.assertDenied(self.bash(self.outside, f"bash -c \"cd {p} && {G} {CM} -m x\"", self.fresh), "cadgentic:commit")
        self.assertDenied(self.bash(self.outside, f"eval \"cd {p}; {G} {CM} -m x\"", self.fresh), "cadgentic:commit")
        self.assertDenied(self.bash(p, f"for r in a b; do {G} {CM} -m x; done", self.fresh), "cadgentic:commit")
        self.assertDenied(self.bash(p, f"{G} add -A && {{ {G} {CM} -m x; }}", self.fresh), "cadgentic:commit")
        self.assertDenied(self.bash(self.outside, f"S={p}; {G} -C \"$S\" {CM} -m x", self.fresh), "cadgentic:commit")
        self.assertIsNone(self.bash(p, f"(cd {self.outside} && {G} status) && {M}{G} {CM} -m x", self.fresh))

    def test_protected_branches_on_work_projects(self):
        self.assertDenied(self.bash(self.work_main, f"{M}{G} {CM} -m x", self.fresh), "protected branch main")
        self.assertIsNone(self.bash(self.work_feature, f"{M}{G} {CM} -m x", self.fresh))
        self.assertDenied(self.bash(self.work_feature, f"{M}{G} -C {self.work_main} {CM} -m x", self.fresh), "protected")
        self.assertIsNone(self.bash(self.personal, f"{M}{G} {CM} -m x", self.fresh))

    def test_protected_branches_after_a_checkout(self):
        commit = f"{M}{G} {CM} -m x"
        self.assertDenied(self.bash(self.work_feature, f"{G} switch main && {commit}", self.fresh), "protected branch main")
        self.assertIsNone(self.bash(self.work_main, f"{G} checkout -b feature/ABC-124 && {commit}", self.fresh))
        self.assertDenied(self.bash(self.work_main, f"{G} checkout README.md && {commit}", self.fresh), "protected")

    def test_protected_branch_settings(self):
        command = f"{M}{G} {CM} -m x"
        self.assertIsNone(self.bash(self.work_main, command, self.fresh, work_email_domain=None))
        self.assertIsNone(self.bash(self.work_main, command, self.fresh, work_email_domain=""))
        self.assertIsNone(self.bash(self.work_main, command, self.fresh, protected_branches="staging"))
        self.assertDenied(self.bash(self.work_feature, command, self.fresh, protected_branches="feature/ABC-123,main"),
                          "protected branch feature/ABC-123")
        self.assertDenied(self.bash(self.work_main, command, self.fresh, work_email_domain="@EXAMPLE.test"), "protected")

    def test_pushes_onto_protected_branches(self):
        f, m = self.work_feature, self.work_main
        for command in ("git push origin HEAD:main", "git push origin feature/ABC-123:refs/heads/main",
                        "git push -o ci.skip origin @:main"):
            self.assertDenied(self.bash(f, command), "push feature/ABC-123 to the protected branch main")
        for command in ("git push -f origin main", "git push --force-with-lease origin main", "git push -uf origin main",
                        "git push origin +main", "git push --all --force origin"):
            self.assertDenied(self.bash(m, command), "force push the protected branch main")
        for command in ("git push origin :main", "git push origin --delete main", "git push -d origin refs/heads/main"):
            self.assertDenied(self.bash(m, command), "delete the protected branch main")
        for command in ("git push", "git push -u origin feature/ABC-123", "git push origin HEAD",
                        "git push --force origin feature/ABC-123", "git switch main && git push origin HEAD:main"):
            self.assertIsNone(self.bash(f, command), command)
        for command in ("git push", "git push origin main", "git push origin HEAD:main", "git push --all origin"):
            self.assertIsNone(self.bash(m, command), command)
        self.assertIsNone(self.bash(self.personal, "git push origin HEAD:main"))

    def test_branch_writes_on_protected_branches(self):
        m = self.work_main
        for command, verb in (("git merge feature/ABC-123", "merge into"), ("git cherry-pick abc123", "cherry-pick onto"),
                              ("git revert abc123", "revert a commit on"), ("git am fix.patch", "apply patches to"),
                              ("git pull origin feature/ABC-123", "pull into"),
                              ("git pull --rebase origin feature/ABC-123", "pull into")):
            self.assertDenied(self.bash(m, command), f"{verb} the protected branch main")
        self.assertDenied(self.bash(self.work_feature, "git switch main && git merge feature/ABC-123"), "merge into")
        for command in ("git merge origin/main", "git merge --ff-only refs/remotes/origin/main",
                        "git merge -m \"sync\" origin/main", "git merge", "git merge --abort", "git cherry-pick --quit",
                        "git pull", "git pull origin main", "git switch feature/ABC-123 && git merge main"):
            self.assertIsNone(self.bash(m, command), command)
        self.assertIsNone(self.bash(self.work_feature, "git merge main"))
        self.assertIsNone(self.bash(self.personal, "git merge feature/x"))

    def test_deploy_skills_land_on_protected_branches(self):
        merge = "git merge --no-edit feature/ABC-123"
        self.assertIsNone(self.bash(self.work_main, f"CLAUDE_SKILL=go-live {merge}", self.go_live))
        self.assertIsNone(self.bash(self.work_main, f"CLAUDE_SKILL=go-live {merge}", "/nonexistent.jsonl"))
        self.assertDenied(self.bash(self.work_main, f"CLAUDE_SKILL=go-live {merge}", self.none), "merge into")
        self.assertDenied(self.bash(self.work_main, f"CLAUDE_SKILL=commit {merge}", self.go_live), "merge into")
        push = "git push origin HEAD:main"
        self.assertIsNone(self.bash(self.work_feature, f"CLAUDE_SKILL=preview {push}", self.deploy))
        self.assertIsNone(self.bash(self.work_feature, f"CLAUDE_SKILL=preview {push}", self.deploy_started))
        self.assertDenied(self.bash(self.work_feature, f"CLAUDE_SKILL=preview {push}", self.go_live), "push")
        self.assertDenied(self.bash(self.work_feature, f"CLAUDE_SKILL=preview {push} --force", self.deploy),
                          "force push")

    def test_issues_need_the_marker_everywhere(self):
        self.assertDenied(self.bash(self.outside, "gh issue create --title x"), "cadgentic:issue")
        self.assertDenied(self.bash(self.personal, "gh issue -R a/b new"), "cadgentic:issue")
        self.assertIsNone(self.bash(self.outside, "CLAUDE_SKILL=issue gh issue create -R a/b"))
        self.assertIsNone(self.bash(self.outside, "gh issue list --search create"))

    def test_pull_requests_need_the_marker_on_work_projects(self):
        self.assertDenied(self.bash(self.work_feature, "gh pr create --title x"), "cadgentic:pull-request")
        self.assertDenied(self.bash(self.outside, f"cd {self.work_feature} && gh pr create --fill"), "pull-request")
        self.assertIsNone(self.bash(self.work_feature, "CLAUDE_SKILL=pull-request gh pr create --title x"))
        self.assertIsNone(self.bash(self.personal, "gh pr create --title x"))

    def test_merges_into_a_theme_deploy_branch(self):
        t = self.theme
        self.assertDenied(self.bash(t, f"{G} merge feature/x"), "cadgentic:theme-sync")
        self.assertDenied(self.bash(t, f"{G} checkout staging && {G} merge feature/x"), "Merging into staging")
        self.assertDenied(self.bash(t, f"{G} checkout README.md && {G} merge feature/x"), "Merging into main")
        self.assertDenied(self.bash(self.theme_feature, f"{G} checkout main && {G} merge feature/x"), "Merging into main")
        self.assertDenied(self.bash(self.outside, f"{G} -C {t} merge feature/x"), "cadgentic:theme-sync")
        self.assertDenied(self.bash(t, f"{G} pull --rebase origin refs/heads/feature/x"), "Pulling feature/x into main")
        for command in (f"{G} merge --abort", f"{G} merge --quit", f"{G} pull", f"{G} pull origin main",
                        f"{G} switch feature/x && {G} merge main", f"{G} checkout -b feature/y && {G} merge main"):
            self.assertIsNone(self.bash(t, command), command)
        self.assertIsNone(self.bash(self.theme_feature, f"{G} merge main"))
        self.assertIsNone(self.bash(self.personal, f"{G} merge feature/x"))

    def test_gh_pr_merge_on_theme_repos(self):
        self.assertDenied(self.bash(self.theme, "gh pr merge 1 --merge"), "cadgentic:theme-sync")
        self.assertDenied(self.bash(self.theme_feature, "gh pr -R a/b merge 1"), "gh pr merge")
        self.assertIsNone(self.bash(self.personal, "gh pr merge 1"))
        self.assertIsNone(self.bash(self.theme, "gh pr view 1"))

    def test_pull_request_merges_and_approvals_on_work_projects(self):
        w = self.work_feature
        for command in ("gh pr merge 1 --squash", "gh pr -R a/b review 1 --approve", "gh pr review 1 -a -b ok"):
            self.assertDenied(self.bash(w, command), "Merging or approving")
        self.assertIsNone(self.bash(w, "gh pr review 1 --comment -b x"))
        self.assertIsNone(self.bash(self.personal, "gh pr review 1 --approve"))

    def test_bitbucket_pull_requests(self):
        create = {"tool_name": "mcp__bb__createBitbucketRepoPullRequest", "tool_input": {}, "cwd": self.outside}
        self.assertDenied(self.run_guard({**create, "transcript_path": self.none}), "cadgentic:pull-request")
        self.assertIsNone(self.run_guard({**create, "transcript_path": self.pr_skill}))
        self.assertIsNone(self.run_guard({**create, "transcript_path": self.pr_typed}))
        self.assertIsNone(self.run_guard({**create, "transcript_path": self.pr_started}))
        self.assertIsNone(self.run_guard({**create, "transcript_path": "/nonexistent.jsonl"}))
        read = {"tool_name": "mcp__bitbucket__getBitbucketRepoPullRequest", "tool_input": {}, "cwd": self.outside}
        self.assertIsNone(self.run_guard({**read, "transcript_path": self.none}))
        for tool in ("mcp__bitbucket__mergeBitbucketRepoPullRequest", "mcp__bb__approveBitbucketRepoPullRequest"):
            payload = {"tool_name": tool, "tool_input": {}, "cwd": self.outside, "transcript_path": self.pr_skill}
            self.assertDenied(self.run_guard(payload), "blocked")

    def test_off_switch(self):
        self.assertIsNone(self.bash(self.personal, f"{G} {CM} -m x", enforce_skills="false"))
        self.assertIsNone(self.bash(self.outside, "gh issue create", enforce_skills="false"))
        merge = {"tool_name": "mcp__bitbucket__mergeBitbucketRepoPullRequest", "tool_input": {}, "cwd": self.outside}
        self.assertIsNone(self.run_guard(merge, enforce_skills="false"))
        self.assertIsNone(self.bash(self.theme, f"{G} merge feature/x", enforce_skills="false"))
        self.assertIsNone(self.bash(self.theme, "gh pr merge 1", enforce_skills="false"))
        self.assertIsNone(self.bash(self.work_feature, "git push origin HEAD:main", enforce_skills="false"))
        self.assertDenied(self.bash(self.personal, f"{G} {CM} -m x", enforce_skills="true"), "cadgentic:commit")

    def test_lowercase_option_names(self):
        payload = {"tool_name": "Bash", "tool_input": {"command": f"{G} {CM} -m x"}, "cwd": self.personal}
        self.assertIsNone(self.run_guard(payload, raw_env={"CLAUDE_PLUGIN_OPTION_enforce_skills": "false"}))

    def test_other_tools_and_bad_input(self):
        self.assertIsNone(self.run_guard({"tool_name": "Read", "tool_input": {"file_path": "/x"}}))
        r = subprocess.run([sys.executable, GUARD], input="not json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "")


if __name__ == "__main__":
    unittest.main()
