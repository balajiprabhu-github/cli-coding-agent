import unittest

from codeagent.application.tool_registry import ToolRegistry
from codeagent.domain.message import ToolCall, ToolSpec
from codeagent.domain.ports import Tool


class Echo(Tool):
    def __init__(self, name="echo"):
        self._spec = ToolSpec(name, "echo", {"type": "object", "properties": {}})

    @property
    def spec(self):
        return self._spec

    def run(self, text="", **_):
        if text == "boom":
            raise RuntimeError("it broke")
        return f"echo {text}"


class ToolRegistryTest(unittest.TestCase):
    def test_specs_list_every_registered_tool(self):
        registry = ToolRegistry()
        a, b = Echo("a"), Echo("b")
        registry.register(a)
        registry.register(b)
        self.assertEqual(registry.specs, (a.spec, b.spec))

    def test_run_passes_arguments_to_the_named_tool(self):
        registry = ToolRegistry()
        registry.register(Echo())
        self.assertEqual(registry.run(ToolCall("echo", {"text": "hi"})), "echo hi")

    def test_unknown_tool_returns_error_text(self):
        self.assertEqual(ToolRegistry().run(ToolCall("zzz", {})), "error: unknown tool 'zzz'")

    def test_a_failing_tool_returns_error_text_instead_of_raising(self):
        registry = ToolRegistry()
        registry.register(Echo())
        self.assertEqual(registry.run(ToolCall("echo", {"text": "boom"})), "error: it broke")

    def test_duplicate_name_is_refused(self):
        registry = ToolRegistry()
        registry.register(Echo())
        with self.assertRaises(ValueError):
            registry.register(Echo())
        self.assertEqual(len(registry.specs), 1)


if __name__ == "__main__":
    unittest.main()
