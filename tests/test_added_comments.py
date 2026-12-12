import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "prune-comments", "added-comments.pl")


def sh(cwd, *args):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout


class AddedCommentsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        sh(self.repo, "git", "init", "-q")
        sh(self.repo, "git", "config", "user.email", "dev@personal.test")
        sh(self.repo, "git", "config", "user.name", "Test")
        self.write("a.py", "def f(x):\n    return x\n")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-q", "-m", "init")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.repo, name), "w") as f:
            f.write(text)

    def run_script(self):
        return sh(self.repo, SCRIPT).splitlines()

    def test_docstrings_in_a_tracked_file(self):
        self.write("a.py", 'def f(x):\n    """Return x unchanged."""\n    return x\n\n\n'
                           'def g(x):\n    """\n    Double x.\n    """\n    # a hash comment\n    return x * 2\n')
        self.assertEqual(self.run_script(), [
            'a.py:2: """Return x unchanged."""',
            "a.py:8: Double x.",
            "a.py:10: # a hash comment",
        ])

    def test_single_quoted_and_raw_docstrings(self):
        self.write("a.py", "def f(x):\n    '''Return x.'''\n    return x\n\n\n"
                           'def g(x):\n    r"""Match \\d+.\n\n    More.\n    """\n    return x\n')
        self.assertEqual(self.run_script(), [
            "a.py:2: '''Return x.'''",
            'a.py:7: r"""Match \\d+.',
            "a.py:9: More.",
        ])

    def test_docstring_in_an_untracked_file(self):
        self.write("b.py", '"""Module summary."""\n\nX = 1\n')
        self.assertEqual(self.run_script(), ['b.py:1: """Module summary."""'])


if __name__ == "__main__":
    unittest.main()
