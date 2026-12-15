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

    def test_markers_after_code(self):
        self.write("calc.py", "def half(n):\n    return n // 2\n\n\ndef third(n):\n    return n // 3  # round down\n")
        self.write("label.js", 'const label = "Item # " + n;\nconst s = "a // b"; // shown in the cart\n')
        self.write("run.sh", 'echo "a # b"\necho done # tell the user\n')
        self.write("tabs.liquid", "<p>Order # {{ order.name }}</p>\n{%- # note -%}\n<script>\n  init(); // after load\n"
                                  '</script>\n{% schema %}\n{"info": "Links to # followed by this anchor."}\n'
                                  "{% endschema %}\n")
        self.assertEqual(self.run_script(), [
            "calc.py:6: return n // 3  # round down",
            'label.js:2: const s = "a // b"; // shown in the cart',
            "run.sh:2: echo done # tell the user",
            "tabs.liquid:2: {%- # note -%}",
            "tabs.liquid:4: init(); // after load",
        ])

    def test_html_comment_after_code(self):
        self.write("card.js", 'const html = "<!-- card -->";\n')
        self.write("card.liquid", '<div class="card"><!-- filled by card.js --></div>\n')
        self.assertEqual(self.run_script(), ['card.liquid:1: <div class="card"><!-- filled by card.js --></div>'])

    def test_lines_changed_or_added_inside_a_block_comment(self):
        self.write("a.js", "x = 1\n/*\n Old text.\n*/\n")
        self.write("b.html", "<p>hi</p>\n<!--\n  Old note about layout.\n-->\n")
        self.write("c.liquid", "{% comment %}\n  Old liquid note.\n{% endcomment %}\n")
        self.write("d.css", "a {\n  color: red;\n}\n/*\n * Old star note.\n */\n")
        self.write("tabs.liquid", "{% comment %}\n  Renders the tabs.\n{% endcomment %}\n<div class=\"tabs\"></div>\n")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-q", "-m", "comments")

        self.write("a.js", "x = 1\n/*\n New text.\n*/\n")
        self.write("b.html", "<p>hi</p>\n<!--\n  New note about layout.\n-->\n")
        self.write("c.liquid", "{% comment %}\n  New liquid note.\n{% endcomment %}\n")
        self.write("d.css", "a {\n  color: red;\n}\n/*\n * New star note.\n */\n")
        self.write("tabs.liquid", "{% comment %}\n  Renders the tabs.\n  Added a second line here.\n{% endcomment %}\n"
                                  "<div class=\"tabs\"></div>\n")

        self.assertEqual(self.run_script(), [
            "a.js:3: New text.",
            "b.html:3: New note about layout.",
            "c.liquid:2: New liquid note.",
            "d.css:5: * New star note.",
            "tabs.liquid:3: Added a second line here.",
        ])

    def test_code_after_a_multiline_string(self):
        self.write("a.py", 'SQL = """\nSELECT 1\n"""\nHELP = dedent("""\n    Usage: run it.\n""")\n\n\n'
                           'def f(x):\n    return x * 2\n')
        self.assertEqual(self.run_script(), [])

    def test_a_run_of_hashes(self):
        self.write("a.py", "def f(x):\n    ## Section header\n    return x\n")
        self.write("c.c", "#include <stdio.h>\n")
        self.assertEqual(self.run_script(), ["a.py:2: ## Section header"])


if __name__ == "__main__":
    unittest.main()
