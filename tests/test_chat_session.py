import unittest

from codeagent.application.chat_session import ChatSession
from codeagent.domain.message import Role
from codeagent.domain.ports import ChatModel


class FakeModel(ChatModel):
    """Stands in for a real LLM, so tests need no Ollama."""

    def __init__(self, chunks=("Hel", "lo"), fail=False):
        self.chunks, self.fail, self.calls = chunks, fail, []

    @property
    def name(self):
        return "fake"

    def stream(self, messages, system):
        self.calls.append((list(messages), system))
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
        messages, system = model.calls[1]
        self.assertEqual(system, "sys")
        self.assertEqual([m.content for m in messages], ["one", "Hello", "two"])

    def test_failed_turn_is_dropped(self):
        session = ChatSession(FakeModel(fail=True), "sys")
        with self.assertRaises(RuntimeError):
            list(session.ask("hi"))
        self.assertEqual(session.history, ())

    def test_clear(self):
        session = ChatSession(FakeModel(), "sys")
        list(session.ask("hi"))
        session.clear()
        self.assertEqual(session.history, ())


if __name__ == "__main__":
    unittest.main()
