# CLAUDE.md

## Project context

This project is a clone of coding-agent CLIs such as Claude Code and Codex CLI, built as a learning project. It is a Python terminal app (`codeagent/`) that chats with a model (currently Ollama) and gives it tools such as file read/write, a trust prompt and a path guard. It also has a context registry, which loads project instructions into each request.

Keep the scope in mind: the goal is to reproduce the behaviour of those CLIs in a clear, well-structured way. Do not add unrelated features.

## Architecture: Clean Architecture (Uncle Bob)

Follow Clean Architecture strictly. Dependencies point inward only:

```
interface  ->  application  ->  domain
infrastructure  ->  application / domain
```

- `codeagent/domain/`: entities, value objects and ports (abstract interfaces). It has no I/O and imports nothing from other layers or third-party libraries.
- `codeagent/application/`: use cases and orchestration (chat session, tool registry, context registry). It depends only on the domain and its ports.
- `codeagent/infrastructure/`: adapters that implement the ports (Ollama client, file tools, trust store, AGENT.md reader, safety checks). It is the only layer that touches the filesystem, network or external SDKs.
- `codeagent/interface/`: the CLI, spinner, prompts and welcome screen. This is the delivery mechanism.
- `codeagent/main.py` and `infrastructure/factory.py` are the composition root, where concrete classes are wired to ports.

Rules:
- An inner layer must never import from an outer layer.
- When a use case needs something external, define a port in `domain/ports.py` and implement it in `infrastructure/`. Do not reach out from the application layer.
- Keep business rules out of the CLI and out of adapters.
- Put new code in the layer that matches its responsibility. If it doesn't fit cleanly, say so before adding it.

## Git workflow: trunk-based development

- Work directly on `main` and push to `main`. Do not create feature branches.
- Do not open pull requests, and do not create a PR for each commit.
- Make small, focused commits and push them often.
- Do not merge, rebase or force-push in ways that rewrite shared history on `main`.
- Only commit or push when I ask you to.

## Testing

- Tests live in `tests/`. Add or update tests for behaviour you change.
- Domain and application tests should use fakes for ports, not real I/O.
