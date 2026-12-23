import unittest

from codeagent.application.chat_session import ChatSession
from codeagent.application.context_registry import ContextRegistry
from codeagent.domain.context import Context, ContextSpec
from codeagent.domain.message import Message, Role
from codeagent.domain.ports import ChatModel, ContextProvider


class RecordingModel(ChatModel):
    def __init__(self):
        self.requests = []

    @property
    def name(self):
        return "rec"

    def stream(self, request):
        self.requests.append(request)
        yield "ok"


class Fixed(ContextProvider):
    def __init__(self, name, *texts):
        self._name, self._texts = name, texts

    @property
    def spec(self):
        return ContextSpec(self._name, "test")

    def provide(self):
        return Context(tuple(Message(Role.USER, t) for t in self._texts))


class Counting(Fixed):
    n = 0

    def provide(self):
        Counting.n += 1
        return Context((Message(Role.USER, str(Counting.n)),))


class ContextRegistryTest(unittest.TestCase):
    def test_messages_combine_providers_in_registration_order(self):
        registry = ContextRegistry()
        registry.register(Fixed("first", "one"))
        registry.register(Fixed("second", "two"))
        self.assertEqual([m.content for m in registry.messages()], ["one", "two"])
        self.assertEqual(registry.names, ("first", "second"))

    def test_providers_are_called_on_every_request(self):
        Counting.n = 0
        registry = ContextRegistry()
        registry.register(Counting("count"))
        self.assertEqual(registry.messages()[0].content, "1")
        self.assertEqual(registry.messages()[0].content, "2")

    def test_duplicate_provider_name_is_refused(self):
        registry = ContextRegistry()
        registry.register(Fixed("x"))
        with self.assertRaises(ValueError):
            registry.register(Fixed("x"))

    def test_unregister_removes_provider(self):
        registry = ContextRegistry()
        registry.register(Fixed("a", "a"))
        registry.unregister("a")
        self.assertEqual(registry.messages(), ())

    def test_session_request_has_context_before_history(self):
        registry = ContextRegistry()
        registry.register(Fixed("notes", "project note"))
        model = RecordingModel()
        session = ChatSession(model, "sys", context=registry)
        list(session.ask("hello"))
        request = model.requests[0]
        self.assertEqual(request.system, "sys")
        self.assertEqual([m.content for m in request.messages], ["project note", "hello"])


if __name__ == "__main__":
    unittest.main()
