"""The optional delta helper should give us a useful error to debug."""

import unittest
from contextlib import redirect_stderr
from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.evaluator import Evaluator


class EvaluatorDebugTest(unittest.TestCase):
    def testDeltaMoveReportsTypeErrors(self):
        problem = SimpleNamespace(lectures=[], preferences=[])
        evaluator = Evaluator(problem, 1, 1, 1, 1, 10, 10, 10, 10)
        move = Mock()
        error = TypeError("demo error")
        stderr = StringIO()

        with patch.object(evaluator, "eval", side_effect=error):
            with redirect_stderr(stderr), self.assertRaises(TypeError) as caught:
                evaluator.deltaMove(None, move, None)

        # Don't hide the original error or lose its traceback.
        self.assertIs(caught.exception, error)
        self.assertIn("deltaMove failed; check the eval arguments", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
