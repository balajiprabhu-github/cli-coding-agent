import unittest

from codeagent.application.chat_session import MAX_TOOL_ROUNDS, ChatSession, ToolRun
from codeagent.domain.message import Role, ToolCall, ToolSpec
from codeagent.domain.ports import ChatModel, ToolSet

READ_FILE = ToolSpec(
    name="read_file",
    description="Read a file",
    parameters={
        "type": "object",
        "properties": {"path": {"type": "string"}},
        "required": ["path"],
    },
)


class FakeModel(ChatModel):
    """Stands in for a real LLM, so tests need no Ollama."""

    def __init__(self, chunks=("Hel", "lo"), fail=False):
        self.chunks, self.fail, self.requests = chunks, fail, []

    @property
    def name(self):
        return "fake"

    def stream(self, request):
        self.requests.append(request)
        if self.fail:
            raise RuntimeError("model down")
        yield from self.chunks


class FakeTools(ToolSet):
    """Records each call and answers with a fixed result."""

    def __init__(self, specs=(READ_FILE,), result="file text"):
        self._specs, self.result, self.calls = list(specs), result, []

    @property
    def specs(self):
        return self._specs

    def run(self, call):
        self.calls.append(call)
        return self.result


class ToolModel(ChatModel):
    """Answers each call with the next scripted reply: a list of chunks and tool calls."""

    def __init__(self, *replies):
        self.replies, self.requests = list(replies), []

    @property
    def name(self):
        return "fake-tools"

    def stream(self, request):
        self.requests.append(request)
        yield from self.replies.pop(0)


class ChatSessionTest(unittest.TestCase):
    def test_streams_chunks_and_records_both_turns(self):
        session = ChatSession(FakeModel(), "sys")
        self.assertEqual(list(session.ask("hi")), ["Hel", "lo"])
        self.assertEqual([(m.role, m.content) for m in session.history],
                         [(Role.USER, "hi"), (Role.ASSISTANT, "Hello")])

    def test_resends_history_and_system_prompt(self):
        model = FakeModel()
        session = ChatSession(model, "sys")
        list(session.ask("one"))
        list(session.ask("two"))
        request = model.requests[1]
        self.assertEqual(request.system, "sys")
        self.assertEqual([m.content for m in request.messages], ["one", "Hello", "two"])

    def test_failed_turn_is_dropped_from_history_but_traced(self):
        session = ChatSession(FakeModel(fail=True), "sys")
        with self.assertRaises(RuntimeError):
            list(session.ask("hi"))
        self.assertEqual(session.history, ())
        self.assertEqual(session.turns[0].error, "RuntimeError: model down")

    def test_clear_keeps_trace(self):
        session = ChatSession(FakeModel(), "sys")
        list(session.ask("hi"))
        session.clear()
        self.assertEqual(session.history, ())
        self.assertEqual(len(session.turns), 1)

    def test_turns_record_each_request_with_its_history(self):
        session = ChatSession(FakeModel(), "sys")
        list(session.ask("one"))
        list(session.ask("two"))
        first, second = session.turns
        self.assertEqual(first.reply, "Hello")
        self.assertEqual(len(first.request.messages), 1)
        self.assertEqual(len(second.request.messages), 3)

    def test_request_json_includes_system_messages_and_tool_schema(self):
        session = ChatSession(FakeModel(), "sys", tools=FakeTools(specs=(READ_FILE,)))
        list(session.ask("hi"))
        payload = session.turns[0].request.to_dict()
        self.assertEqual(payload["messages"], [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "hi"},
        ])
        self.assertEqual(payload["tools"], [{
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "Read a file",
                "parameters": READ_FILE.parameters,
            },
        }])


    def test_tool_call_runs_and_result_goes_back_to_the_model(self):
        call = ToolCall("read_file", {"path": "a.txt"})
        model = ToolModel([call], ["The file says hi."])
        tools = FakeTools(result="hi")
        session = ChatSession(model, "sys", tools=tools)
        pieces = list(session.ask("what is in a.txt?"))

        self.assertEqual(tools.calls, [call])
        self.assertEqual(pieces, [ToolRun(call, "hi"), "The file says hi."])
        self.assertEqual([(m.role, m.content) for m in session.history], [
            (Role.USER, "what is in a.txt?"),
            (Role.ASSISTANT, ""),
            (Role.TOOL, "hi"),
            (Role.ASSISTANT, "The file says hi."),
        ])
        # The second request carries the tool result back to the model.
        second = model.requests[1].to_dict()["messages"]
        self.assertEqual(second[2], {"role": "assistant", "content": "", "tool_calls": [
            {"function": {"name": "read_file", "arguments": {"path": "a.txt"}}}]})
        self.assertEqual(second[3], {"role": "tool", "content": "hi", "tool_name": "read_file"})

    def test_turns_record_tool_calls(self):
        call = ToolCall("read_file", {"path": "a.txt"})
        session = ChatSession(ToolModel([call], ["done"]), "sys", tools=FakeTools())
        list(session.ask("hi"))
        self.assertEqual(session.turns[0].tool_calls, (call,))
        self.assertEqual(session.turns[1].tool_calls, ())

    def test_tool_call_without_tools_returns_an_error_result(self):
        call = ToolCall("read_file", {"path": "a.txt"})
        session = ChatSession(ToolModel([call], ["ok"]), "sys")
        pieces = list(session.ask("hi"))
        self.assertEqual(pieces[0].result, "error: no tools are enabled")

    def test_failure_during_tool_loop_drops_the_whole_turn(self):
        call = ToolCall("read_file", {"path": "a.txt"})
        model = ToolModel([call])  # the second call finds no scripted reply
        session = ChatSession(model, "sys", tools=FakeTools())
        with self.assertRaises(IndexError):
            list(session.ask("hi"))
        self.assertEqual(session.history, ())

    def test_endless_tool_calls_are_stopped(self):
        call = ToolCall("read_file", {"path": "a.txt"})
        model = ToolModel(*[[call] for _ in range(MAX_TOOL_ROUNDS + 1)])
        session = ChatSession(model, "sys", tools=FakeTools())
        with self.assertRaises(RuntimeError):
            list(session.ask("hi"))
        self.assertEqual(session.history, ())
        self.assertEqual(len(model.requests), MAX_TOOL_ROUNDS)


if __name__ == "__main__":
    unittest.main()
