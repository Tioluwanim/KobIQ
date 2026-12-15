# Agents and Tools

## Status: NOT IMPLEMENTED

The Intelligence Engine does not yet include a production supervisor, specialist-agent runtime,
central typed tool registry, conversational Copilot, conversation history or LLM-provider
adapter. No agent can access a shell, SQL, arbitrary Python or financial write operation because
no such agent tool surface has been registered.

The current deterministic Twin, Guardian, simulation and opportunity matching services should be
the only future approved capabilities. Before a Copilot is enabled, implement strict schemas,
user ownership enforcement, per-tool scopes, bounded execution, audit metadata, prompt-injection
handling, context minimization and a deterministic fallback. Provider privacy and model terms must
be reviewed before any personal data is sent externally.

Model/provider candidates and exact research boundaries are in [model-research.md](./model-research.md).
