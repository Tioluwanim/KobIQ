# Provenance and Confidence

## Provenance
Every twin snapshot includes `provenance.sources_used` and `provenance.evidence`.
Evidence entries contain:
- claim
- status (confirmed/user_reported/observed/external_reported/estimated/predicted/disputed/unknown)
- confidence (high/moderate/low/unknown)
- source refs (source id/kind/label/trust/timestamps/url when available)
- notes/conflicts

## Confidence method (rule-based, documented)
`confidence_from_freshness(...)`:
- unknown: no usable data
- low: stale data
- moderate: partial/stale-mixed/estimated data
- high: fresh, non-partial data

This is deterministic and does not use LLM judgment.

## Conflict policy
Authority rules (`source_registry/policies.py`) define preferred source order by domain.
Current foundation surfaces missing/conflicting context as notes/warnings; full conflict persistence is planned.
