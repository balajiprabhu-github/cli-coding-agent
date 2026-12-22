import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from codeagent.infrastructure import trust_store
from codeagent.interface.trust import ensure_trusted


class TrustTest(unittest.TestCase):
    def setUp(self):
        self._home = tempfile.TemporaryDirectory()
        self._folder = tempfile.TemporaryDirectory()
        self.folder = os.path.realpath(self._folder.name)
        self._env = mock.patch.dict(os.environ, {"CODEAGENT_HOME": self._home.name})
        self._env.start()

    def tearDown(self):
        self._env.stop()
        self._home.cleanup()
        self._folder.cleanup()

    def tty(self, value=True):
        return mock.patch("sys.stdin.isatty", return_value=value)

    def test_untrusted_folder_is_not_trusted(self):
        self.assertFalse(trust_store.is_trusted(self.folder))

    def test_yes_trusts_and_persists(self):
        with self.tty(), redirect_stdout(io.StringIO()):
            self.assertTrue(ensure_trusted(self.folder, ask=lambda _: "yes"))
        self.assertTrue(trust_store.is_trusted(self.folder))
        with open(os.path.join(self._home.name, "trusted_folders.json")) as f:
            self.assertEqual(json.load(f), [self.folder])

    def test_trusted_folder_is_not_asked_again(self):
        trust_store.trust(self.folder)
        ask = mock.Mock()
        with self.tty(False):
            self.assertTrue(ensure_trusted(self.folder, ask=ask))
        ask.assert_not_called()

    def test_anything_but_yes_refuses_and_stores_nothing(self):
        for answer in ("", "no", "n", "sure"):
            with self.tty(), redirect_stdout(io.StringIO()):
                self.assertFalse(ensure_trusted(self.folder, ask=lambda _, a=answer: a))
        self.assertFalse(trust_store.is_trusted(self.folder))

    def test_ctrl_d_refuses(self):
        def eof(_):
            raise EOFError
        with self.tty(), redirect_stdout(io.StringIO()):
            self.assertFalse(ensure_trusted(self.folder, ask=eof))

    def test_no_terminal_refuses_without_asking(self):
        ask = mock.Mock()
        with self.tty(False), redirect_stderr(io.StringIO()) as err:
            self.assertFalse(ensure_trusted(self.folder, ask=ask))
        ask.assert_not_called()
        self.assertIn("not trusted", err.getvalue())

    def test_corrupt_store_counts_as_untrusted(self):
        with open(os.path.join(self._home.name, "trusted_folders.json"), "w") as f:
            f.write("{not json")
        self.assertFalse(trust_store.is_trusted(self.folder))


if __name__ == "__main__":
    unittest.main()
