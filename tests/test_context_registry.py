import unittest

from codeagent.application.chat_session import ChatSession
from codeagent.application.context_registry import ContextRegistry
from codeagent.domain.context import Context
from codeagent.domain.message import Message, Role
from codeagent.domain.ports import ChatModel


class RecordingModel(ChatModel):
    def __init__(self):
        self.requests = []

    @property
    def name(self):
        return "rec"

    def stream(self, request):
        self.requests.append(request)
        yield "ok"


class ContextRegistryTest(unittest.TestCase):
    def test_messages_combine_providers_in_registration_order(self):
        registry = ContextRegistry()
        registry.register("first", lambda: Context((Message(Role.USER, "one"),)))
        registry.register("second", lambda: Context((Message(Role.USER, "two"),)))
        self.assertEqual([m.content for m in registry.messages()], ["one", "two"])
        self.assertEqual(registry.names, ("first", "second"))

    def test_providers_are_called_on_every_request(self):
        counter = {"n": 0}

        def provider():
            counter["n"] += 1
            return Context((Message(Role.USER, str(counter["n"])),))

        registry = ContextRegistry()
        registry.register("count", provider)
        self.assertEqual(registry.messages()[0].content, "1")
        self.assertEqual(registry.messages()[0].content, "2")

    def test_duplicate_provider_name_is_refused(self):
        registry = ContextRegistry()
        registry.register("x", Context)
        with self.assertRaises(ValueError):
            registry.register("x", Context)

    def test_unregister_removes_provider(self):
        registry = ContextRegistry()
        registry.register("a", lambda: Context((Message(Role.USER, "a"),)))
        registry.unregister("a")
        self.assertEqual(registry.messages(), ())

    def test_session_request_has_context_before_history(self):
        registry = ContextRegistry()
        registry.register("notes", lambda: Context((Message(Role.USER, "project note"),)))
        model = RecordingModel()
        session = ChatSession(model, "sys", context=registry)
        list(session.ask("hello"))
        request = model.requests[0]
        self.assertEqual(request.system, "sys")
        self.assertEqual([m.content for m in request.messages], ["project note", "hello"])


if __name__ == "__main__":
    unittest.main()
