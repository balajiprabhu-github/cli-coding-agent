import os
import tempfile
import unittest

from codeagent.infrastructure.safety import MAX_READ_BYTES, Guard, SafetyError, check_size


class GuardTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self._tmp.name)
        self.outside = os.path.realpath(tempfile.mkdtemp())
        self.guard = Guard(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def test_relative_path_inside_root_is_allowed(self):
        self.assertEqual(self.guard.resolve("src/app.py"), os.path.join(self.root, "src", "app.py"))

    def test_parent_escape_is_refused(self):
        with self.assertRaises(SafetyError):
            self.guard.resolve("../secret.txt")

    def test_nested_parent_escape_is_refused(self):
        with self.assertRaises(SafetyError):
            self.guard.resolve("a/../../secret.txt")

    def test_absolute_path_outside_root_is_refused(self):
        with self.assertRaises(SafetyError):
            self.guard.resolve(os.path.join(self.outside, "x.txt"))

    def test_absolute_path_inside_root_is_allowed(self):
        inside = os.path.join(self.root, "ok.txt")
        self.assertEqual(self.guard.resolve(inside), inside)

    def test_symlink_pointing_outside_is_refused(self):
        link = os.path.join(self.root, "link")
        os.symlink(self.outside, link)
        with self.assertRaises(SafetyError):
            self.guard.resolve("link/x.txt")

    def test_symlinked_file_pointing_outside_is_refused(self):
        target = os.path.join(self.outside, "t.txt")
        open(target, "w").close()
        os.symlink(target, os.path.join(self.root, "f.txt"))
        with self.assertRaises(SafetyError):
            self.guard.resolve("f.txt")

    def test_root_itself_is_refused_unless_allowed(self):
        with self.assertRaises(SafetyError):
            self.guard.resolve(".")
        self.assertEqual(self.guard.resolve(".", allow_root=True), self.root)

    def test_dot_git_is_protected(self):
        with self.assertRaises(SafetyError):
            self.guard.resolve(".git/config")
        with self.assertRaises(SafetyError):
            self.guard.resolve("sub/.GIT/HEAD")

    def test_empty_and_nul_paths_are_refused(self):
        with self.assertRaises(SafetyError):
            self.guard.resolve("")
        with self.assertRaises(SafetyError):
            self.guard.resolve("a\x00b")

    def test_size_limit(self):
        check_size("x" * MAX_READ_BYTES, MAX_READ_BYTES, "file")
        with self.assertRaises(SafetyError):
            check_size("x" * (MAX_READ_BYTES + 1), MAX_READ_BYTES, "file")


if __name__ == "__main__":
    unittest.main()
