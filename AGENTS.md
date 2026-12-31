# Agent instructions

Read [the engineering guide](docs/engineering-guide.md), [README](README.md), [Introduction](INTRODUCTION.md), the affected schema/fixture, and its consumers before changing a contract.

- Keep Python, Java, outbox, fixtures, examples, and docs semantically aligned.
- Preserve compatibility or explicitly document a breaking change and migration.
- Validate both valid and invalid payload behavior; do not rely on schema shape alone for authorization.
- Do not add credentials, secrets, or unnecessary personal data to shared events.
- Run relevant README test commands (including Docker-dependent tests when available) and `git diff --check`.

Use the [documentation skill](.agents/skills/documentation-maintenance/SKILL.md) and [read-only reviewer](.agents/agents/documentation-reviewer.md) for documentation changes.

## Agents and skills for this code

Read the matching file before you start; Claude Code loads them by itself.

| File | Use for |
|---|---|
| [`contracts-ereignis`](.claude/skills/contracts-ereignis/SKILL.md) | Skill: Ereignisvertrag anlegen oder ändern |
| [`contracts-factory-spec`](.claude/skills/contracts-factory-spec/SKILL.md) | Skill: factory-spec/v1, Nachweis-, Quittungs- oder Trailer-Format ändern |
| [`contracts-release`](.claude/skills/contracts-release/SKILL.md) | Skill: Neue Version von sdlc-contracts oder sdlc-outbox veröffentlichen und in ACTOR, SpecLab und den anderen Nutzern einspielen |
| [`contracts-kompatibilitaet-reviewer`](.claude/agents/contracts-kompatibilitaet-reviewer.md) | Agent: Prüft Vertragsänderungen auf Brüche für Sender und Empfänger und auf Abweichung zwischen Java, Python, Schema und Fixtures |
