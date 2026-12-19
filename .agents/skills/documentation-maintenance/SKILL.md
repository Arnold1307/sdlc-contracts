---
name: sdlc-contracts-documentation-maintenance
description: Use when documenting or changing shared schemas, event contracts, Python/Java packages, fixtures, or outbox behavior.
---

# sdlc-contracts documentation maintenance

Read [the engineering guide](../../../docs/engineering-guide.md), the relevant schema, fixtures, README test guidance, and known consumer docs.

## Workflow

1. Determine the canonical contract and whether a change is additive or breaking.
2. Align schemas, fixtures, Python and Java behavior, outbox, examples, tests, and consumer guidance.
3. State compatibility and migration implications; never repurpose an existing field or event identifier silently.
4. Keep event payloads minimal and free of secrets; distinguish validation from authorization.
5. Run relevant README tests (including Testcontainers/Postgres when required), check links, and run `git diff --check`.

