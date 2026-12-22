"""Step 1 — A streaming chat REPL.

No tools, no agent loop yet. The goal is to understand the three ideas
every later step builds on:

  1. The model is STATELESS. It remembers nothing between calls.
     "Memory" is just the `messages` list that we re-send every turn.
  2. Messages have roles: "system" (rules), "user" (you), "assistant" (model).
  3. Streaming: the model yields small chunks; we print them as they arrive.

Run:  .venv/bin/python agent.py
"""

import sys

from providers import get_provider

SYSTEM_PROMPT = "You are a helpful coding assistant. Be concise."

# Which model backend to use is chosen in providers/__init__.py (PROVIDER / MODEL env vars).
provider = get_provider()


def stream_reply(messages: list) -> str:
    """Send the whole conversation to the model, print tokens as they arrive,
    and return the full assistant text."""
    full_text = ""
    for piece in provider.stream(messages, SYSTEM_PROMPT):
        print(piece, end="", flush=True)
        full_text += piece
    print()
    return full_text


def main() -> None:
    print(f"Chatting with {provider.name}. Commands: /clear  /history  /exit")
    messages: list = []  # <- the ENTIRE memory of the conversation

    while True:
        try:
            user_input = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue
        if user_input == "/exit":
            break
        if user_input == "/clear":
            messages.clear()
            print("(history cleared)")
            continue
        if user_input == "/history":
            for m in messages:
                print(f"[{m['role']}] {m['content'][:80]}")
            continue

        messages.append({"role": "user", "content": user_input})
        try:
            reply = stream_reply(messages)
        except Exception as e:  # server down, model missing, ...
            messages.pop()  # don't keep a user turn that got no answer
            print(f"error: {e}", file=sys.stderr)
            continue
        messages.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    main()
