# Security and Privacy

- Existing APIs use `PrincipalDep`; owner IDs come from the authenticated principal, not the
  request body.
- Event, snapshot, Guardian and simulation history queries constrain by current `user_id`.
- The opportunity recommender calls the existing published/active-owner visibility query.
- No new route accepts credentials, raw bank payloads, arbitrary SQL/Python or provider tool calls.
- Mono integration remains in `bank_connections`; the Intelligence pipeline excludes its
  heuristic-converted transaction amounts.
- Financial calculations stay deterministic. Forecast/anomaly results are separate and labeled.
- Pipeline logs store a run reference and exception type, not payloads or user financial details.
- Raw events hold hashes/source references, not copied raw provider payloads.
- Account deletion cascades through new intelligence tables. Twin snapshots expire after 365 days
  and are capped at 100 per user.
- No model provider is configured; no financial data is sent to third parties.

Per-user data export/erasure APIs, configurable event-history retention, independent retention
jobs, external model privacy controls and a full threat-model test suite remain **NOT IMPLEMENTED**.
