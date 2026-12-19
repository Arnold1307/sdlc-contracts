# Agent instructions

Read [the engineering guide](docs/engineering-guide.md), [README](README.md), [Introduction](INTRODUCTION.md), the affected schema/fixture, and its consumers before changing a contract.

- Keep Python, Java, outbox, fixtures, examples, and docs semantically aligned.
- Preserve compatibility or explicitly document a breaking change and migration.
- Validate both valid and invalid payload behavior; do not rely on schema shape alone for authorization.
- Do not add credentials, secrets, or unnecessary personal data to shared events.
- Run relevant README test commands (including Docker-dependent tests when available) and `git diff --check`.

Use the [documentation skill](.agents/skills/documentation-maintenance/SKILL.md) and [read-only reviewer](.agents/agents/documentation-reviewer.md) for documentation changes.

