import os
import tempfile
import unittest

from codeagent.application.tool_registry import ToolRegistry
from codeagent.domain.message import ToolCall
from codeagent.infrastructure.file_tools import builtin_tools
from codeagent.infrastructure.safety import MAX_READ_BYTES


class FileToolsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self._tmp.name)
        self.tools = ToolRegistry()
        for tool in builtin_tools(self.root):
            self.tools.register(tool)

    def tearDown(self):
        self._tmp.cleanup()

    def run_tool(self, name, **arguments):
        return self.tools.run(ToolCall(name, arguments))

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def test_specs_cover_crud(self):
        names = {spec.name for spec in self.tools.specs}
        self.assertEqual(names, {"list_files", "read_file", "create_file", "update_file", "delete_file"})

    def test_create_then_read(self):
        self.assertEqual(self.run_tool("create_file", path="notes/a.txt", content="hello"), "created notes/a.txt")
        self.assertEqual(self.run_tool("read_file", path="notes/a.txt"), "hello")

    def test_create_refuses_existing_file(self):
        self.run_tool("create_file", path="a.txt", content="one")
        result = self.run_tool("create_file", path="a.txt", content="two")
        self.assertTrue(result.startswith("error:"))
        self.assertEqual(self.run_tool("read_file", path="a.txt"), "one")

    def test_update_changes_existing_file(self):
        self.run_tool("create_file", path="a.txt", content="one")
        self.assertEqual(self.run_tool("update_file", path="a.txt", content="two"), "updated a.txt")
        self.assertEqual(self.run_tool("read_file", path="a.txt"), "two")

    def test_update_refuses_missing_file(self):
        self.assertTrue(self.run_tool("update_file", path="nope.txt", content="x").startswith("error:"))
        self.assertFalse(os.path.exists(self.path("nope.txt")))

    def test_delete_removes_file(self):
        self.run_tool("create_file", path="a.txt", content="x")
        self.assertEqual(self.run_tool("delete_file", path="a.txt"), "deleted a.txt")
        self.assertFalse(os.path.exists(self.path("a.txt")))

    def test_delete_refuses_folder(self):
        os.mkdir(self.path("dir"))
        self.assertTrue(self.run_tool("delete_file", path="dir").startswith("error:"))
        self.assertTrue(os.path.isdir(self.path("dir")))

    def test_list_shows_folders_with_slash_and_hides_git(self):
        os.mkdir(self.path(".git"))
        os.mkdir(self.path("src"))
        self.run_tool("create_file", path="b.txt", content="")
        self.assertEqual(self.run_tool("list_files"), "b.txt\nsrc/")

    def test_list_empty_folder(self):
        self.assertEqual(self.run_tool("list_files", path="."), "(empty folder)")

    def test_writes_cannot_escape_the_folder(self):
        outside = tempfile.mkdtemp()
        self.addCleanup(lambda: os.path.exists(outside) and os.rmdir(outside))
        target = os.path.join(outside, "x.txt")
        self.assertTrue(self.run_tool("create_file", path=target, content="x").startswith("error:"))
        self.assertTrue(self.run_tool("create_file", path="../x.txt", content="x").startswith("error:"))
        self.assertFalse(os.path.exists(target))

    def test_git_folder_is_never_written(self):
        os.mkdir(self.path(".git"))
        self.assertTrue(self.run_tool("create_file", path=".git/hooks/x", content="x").startswith("error:"))
        self.assertTrue(self.run_tool("delete_file", path=".git/config").startswith("error:"))

    def test_read_refuses_big_and_binary_files(self):
        with open(self.path("big.txt"), "w") as f:
            f.write("x" * (MAX_READ_BYTES + 1))
        self.assertTrue(self.run_tool("read_file", path="big.txt").startswith("error:"))
        with open(self.path("bin.dat"), "wb") as f:
            f.write(b"\xff\xfe\x00")
        self.assertTrue(self.run_tool("read_file", path="bin.dat").startswith("error:"))

    def test_unknown_tool_and_bad_arguments_return_errors(self):
        self.assertTrue(self.run_tool("format_disk").startswith("error:"))
        self.assertTrue(self.run_tool("read_file", wrong="x").startswith("error:"))
        self.assertTrue(self.run_tool("create_file", path="a.txt", content=5).startswith("error:"))
        self.assertFalse(os.path.exists(self.path("a.txt")))


if __name__ == "__main__":
    unittest.main()
