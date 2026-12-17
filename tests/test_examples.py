import unittest

from examples.regenerate import EXAMPLES, render_examples


class ExampleTests(unittest.TestCase):
    def test_examples_match_current_comparison_contract(self):
        for name, expected in render_examples().items():
            with self.subTest(name=name):
                self.assertEqual((EXAMPLES / name).read_text(encoding="utf-8"), expected)
