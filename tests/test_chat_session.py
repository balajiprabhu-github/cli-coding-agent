import unittest

from codeagent.application.chat_session import ChatSession
from codeagent.domain.message import Role, ToolSpec
from codeagent.domain.ports import ChatModel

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
        session = ChatSession(FakeModel(), "sys", tools=[READ_FILE])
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


if __name__ == "__main__":
    unittest.main()
