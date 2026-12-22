import json
import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "session-title.py")


def skill(name, args, ts="2026-01-01T00:00:00.000Z"):
    return {"type": "assistant", "timestamp": ts, "message": {"content": [
        {"type": "tool_use", "name": "Skill", "input": {"skill": name, "args": args}}]}}


def started(name, args, ts="2026-01-01T00:00:00.000Z"):
    return {"type": "call-started", "timestamp": ts, "name": "Skill", "input": {"skill": name, "args": args}}


class SessionTitleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()

        def transcript(name, *entries, raw=""):
            path = os.path.join(cls.tmp.name, f"{name}.jsonl")
            with open(path, "w") as f:
                f.write(json.dumps({"type": "user", "message": {"content": "work on it"}}) + "\n" + raw)
                for e in entries:
                    f.write(json.dumps(e) + "\n")
            return path

        cls.none = transcript("none")
        cls.resolved = transcript("resolved", skill("cadgentic:resolve", "27"))
        cls.plain = transcript("plain", skill("resolve", "abc-123 handoff"))
        cls.twice = transcript("twice", skill("cadgentic:resolve", "ABC-1"), skill("cadgentic:resolve", "ABC-2"))
        cls.started = transcript("started", started("cadgentic:resolve", "ABC-7"))
        cls.late_row = transcript("late-row", started("cadgentic:resolve", "ABC-8", "2026-01-01T00:05:00.000Z"),
                                  skill("cadgentic:resolve", "ABC-1"))
        cls.other = transcript("other", skill("cadgentic:ticket", "ABC-123"))
        cls.garbled = transcript("garbled", skill("cadgentic:resolve", "ABC-5"),
                                 raw='{"type": "assistant", "name": "Skill", "resolve"\n')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def title(self, prompt, transcript=None, session_title=None):
        payload = {"hook_event_name": "UserPromptSubmit", "prompt": prompt,
                   "transcript_path": transcript or self.none}
        if session_title:
            payload["session_title"] = session_title
        r = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        if not r.stdout.strip():
            return None
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "UserPromptSubmit")
        return out["sessionTitle"]

    def test_jira_keys_and_urls(self):
        for arg in ("ABC-123", "abc-123", "https://example.atlassian.net/browse/ABC-123?focusedCommentId=1"):
            self.assertEqual(self.title(f"/cadgentic:resolve {arg}"), "ABC-123", arg)

    def test_github_issue_forms(self):
        for arg in ("123", "#123", "owner/repo#123", "https://github.com/owner/repo/issues/123#issuecomment-1"):
            self.assertEqual(self.title(f"/resolve {arg}"), "#123", arg)

    def test_only_the_first_word_counts(self):
        self.assertEqual(self.title("/resolve ABC-123 handoff"), "ABC-123")

    def test_no_title_without_an_issue_or_ticket(self):
        for prompt in ("/resolve", "/resolve https://github.com/owner/repo/pull/12",
                       "/resolve https://bitbucket.org/owner/repo/pull-requests/3", "/resolve owner/repo123",
                       "/resolver ABC-1", "/ticket ABC-1", "/cadgentic:ticket ABC-1", "work on ABC-123"):
            self.assertIsNone(self.title(prompt), prompt)

    def test_command_after_ide_context(self):
        prompt = "<ide_opened_file>The user opened src/app.js</ide_opened_file>\n/resolve ABC-123"
        self.assertEqual(self.title(prompt), "ABC-123")

    def test_typed_command_replaces_a_title(self):
        self.assertEqual(self.title("/resolve ABC-2", session_title="ABC-1"), "ABC-2")

    def test_skill_call_names_the_session_on_the_next_prompt(self):
        self.assertEqual(self.title("looks good", self.resolved), "#27")
        self.assertEqual(self.title("looks good", self.plain), "ABC-123")
        self.assertEqual(self.title("looks good", self.twice), "ABC-2")
        self.assertEqual(self.title("looks good", self.started), "ABC-7")
        self.assertEqual(self.title("looks good", self.late_row), "ABC-8")
        self.assertEqual(self.title("looks good", self.garbled), "ABC-5")

    def test_skill_call_never_replaces_a_title(self):
        self.assertIsNone(self.title("looks good", self.resolved, session_title="my own name"))

    def test_other_skills_and_missing_transcripts_name_nothing(self):
        self.assertIsNone(self.title("looks good", self.other))
        self.assertIsNone(self.title("looks good", "/nonexistent.jsonl"))


if __name__ == "__main__":
    unittest.main()
