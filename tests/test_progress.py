import io
import time
import unittest


from codeagent.interface.progress import Spinner


class FakeTTY(io.StringIO):
    def __init__(self, tty):
        super().__init__()
        self._tty = tty

    def isatty(self):
        return self._tty


class SpinnerTest(unittest.TestCase):
    def test_writes_nothing_when_not_a_terminal(self):
        out = FakeTTY(False)
        spinner = Spinner(out=out)
        spinner.start()
        time.sleep(0.05)
        spinner.stop()
        self.assertEqual(out.getvalue(), "")

    def test_animates_then_clears_its_line_on_stop(self):
        out = FakeTTY(True)
        spinner = Spinner("thinking", interval=0.01, out=out)
        spinner.start()
        time.sleep(0.05)
        spinner.stop()
        text = out.getvalue()
        self.assertIn("thinking...", text)
        self.assertTrue(text.endswith("\r\033[K"))

    def test_stop_without_start_is_safe_and_start_is_idempotent(self):
        out = FakeTTY(True)
        spinner = Spinner(interval=0.01, out=out)
        spinner.stop()
        spinner.start()
        spinner.start()
        spinner.stop()
        spinner.stop()
        self.assertEqual(out.getvalue().count("\r\033[K"), 1)


if __name__ == "__main__":
    unittest.main()
