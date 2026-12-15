# KobIQ Intelligence Engine

The backend Intelligence Engine preserves the existing deterministic financial engine and
financial API behavior while adding persistent user-scoped event projections, Twin snapshots,
rolling-origin payment-outflow baselines, Guardian event review, hypothetical simulation history,
and ranking over published KobIQ opportunities.

The new functionality is **PARTIAL**: PostgreSQL/Redis are unavailable in the current environment,
so migration execution and durable worker behavior are not verified. The forecast covers only
confirmed KobIQ payment orders; bank amounts and personal total spending are excluded. There is no
production LLM, agent runtime, external opportunity feed, or complete Mono ledger ingestion.

See [docs/intelligence/README.md](./intelligence/README.md) for status and
[docs/intelligence/implementation-report.md](./docs/intelligence/implementation-report.md) for
commands, results, limitations, and API links.
