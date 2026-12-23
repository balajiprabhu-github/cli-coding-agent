import os
import tempfile
import unittest

from codeagent.infrastructure.agent_md import FILENAME, MAX_BYTES, AgentMd


class AgentMdTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        self.path = os.path.join(self.root, FILENAME)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, text):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_spec_names_the_source(self):
        self.assertEqual(AgentMd(self.root).spec.name, "agent.md")

    def test_missing_file_gives_no_context(self):
        self.assertEqual(AgentMd(self.root).provide().messages, ())

    def test_blank_file_gives_no_context(self):
        self.write("  \n")
        self.assertEqual(AgentMd(self.root).provide().messages, ())

    def test_file_becomes_a_user_message(self):
        self.write("Use tabs.\n")
        (message,) = AgentMd(self.root).provide().messages
        self.assertEqual(message.role.value, "user")
        self.assertIn("Use tabs.", message.content)

    def test_edits_are_picked_up_on_next_call(self):
        provider = AgentMd(self.root)
        self.write("one")
        self.assertIn("one", provider.provide().messages[0].content)
        self.write("two")
        self.assertIn("two", provider.provide().messages[0].content)

    def test_large_file_is_truncated(self):
        self.write("x" * (MAX_BYTES + 100))
        content = AgentMd(self.root).provide().messages[0].content
        self.assertIn("truncated", content)
        self.assertLess(len(content), MAX_BYTES + 300)

    def test_directory_named_agent_md_is_ignored(self):
        os.mkdir(self.path)
        self.assertEqual(AgentMd(self.root).provide().messages, ())


if __name__ == "__main__":
    unittest.main()
