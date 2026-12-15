# Intelligence Engine: Audit, Research, and Architecture

**Status:** architecture and source audit, 2026-12-15  
**Scope:** backend Intelligence Engine only. No deployment, external credential use, or live
provider integrations were performed.

## Executive decision

Extend the existing deterministic engine instead of replacing it. The current `Decimal`-based
financial engine, authenticated user-scoped APIs, Twin snapshot, Guardian, and in-memory
simulation are the production boundary. New data and models may enrich a clearly labelled
snapshot, but must not silently change the deterministic affordability result.

Use the existing domain modules for ownership and access: `financial_profiles`, `payments`,
`savings`, `bank_connections`, and `opportunities`. Add persistence or external integrations
only where the source, consent, idempotency, privacy, and reuse conditions are known. External
opportunity sources are not ready for automated ingestion based on the research below.

## KobIQ audit

### Existing intelligence capabilities

`app/modules/intelligence/` already contains:

- `engine.py`: recurring financial totals, missing-versus-declared-zero semantics, spending
  breakdown, upcoming commitments, affordability projections, and savings progress.
- `context/financial_context.py`: reads financial-profile records, preferences, savings,
  payment states, and a compact summary of consented bank connections.
- `twin/state/model.py`: deterministic, on-demand Twin with behavior signals, evidence,
  provenance, confidence, assumptions, and data-quality fields.
- `guardian/service.py`: `PROCEED`, `CAUTION`, `PROTECT`, or `UNKNOWN` based on the existing
  deterministic engine.
- `simulation/service.py`: named scenario changes applied to an in-memory copy, with no writes.
- `source_registry/` and `provenance/`: source metadata and evidence structures.
- Authenticated APIs for sources, Twin, Guardian, simulation, and health. Older deterministic
  financial endpoints remain available under `/api/v1/finance/*`.

### Existing ownership boundaries and limitations

- `financial_profiles` owns self-reported entries, balance snapshots, and preferences.
- `payments` owns payment orders; only `SUCCEEDED` rows count as confirmed platform payments.
- `savings` owns plans and confirmed contributions.
- `bank_connections` is implemented, including Mono connection, account, transaction, consent,
  and sync-job models, routes, service, and migration `0009`. Intelligence must read these
  records; it must not implement a second Mono adapter or call Mono directly.
- Bank summaries are currently included only when a connection is `CONNECTED` and consent is
  `GRANTED`. The context exposes a bounded recent sample (up to 200 rows), while the bank sync
  service currently fetches page 1. This is not a complete ledger and must not be used to
  silently recalculate total spending, income, or affordability.
- `opportunities` is the moderated source of user-submitted listings. Students see only
  published entries; edits return a listing to moderation and clear verification. This module
  is not an external catalogue and has no saved-application tracker.
- No durable Intelligence Engine event/snapshot store, generalized ingestion scheduler, or
  independent background-worker framework is present. FastAPI `BackgroundTasks` is used for
  lightweight existing tasks, not durable scheduled ingestion.

### Components to preserve

1. Financial calculations and safety invariants in `engine.py`; do not move money arithmetic
   into an LLM or floating-point model.
2. Existing `finance` and `intelligence` route contracts and auth/user ownership checks.
3. Financial profiles, payment, savings, bank-connection, and opportunity modules as owners of
   their respective data.
4. No-side-effect Guardian and simulation behavior.
5. Explicit unknown/missing data, evidence, and provenance in Twin responses.
6. Backend-only scope; the frontend financial API file is out of scope.

## ZELTA audit

The read-only public checkout inspected was ZELTA commit `c5bcc2c` on `main`
(`C:\Users\User\AppData\Local\Temp\kobiq-zelta-audit`). Its `zelta_ai/brain/` tree and
supporting `financial_twin/`, `agents/`, `agent_tools/`, `llm/`, `providers/`,
`openbanking/`, `opportunities/`, tests, and research/security docs were inspected.
The checkout was not modified and no ZELTA tests were executed in this task.

### Legacy `brain/`

- `pipeline.py` sequences a LangGraph agent and Gemini explanation. It fabricates a default
  wallet when no wallet is supplied, coerces financial inputs to `float`, and returns exception
  text in a success-shaped response. These are unsuitable defaults for KobIQ.
- `brain/agent/loop.py` builds a fixed graph for the Student Model, Bayse/news collection,
  stress, bias, Bayesian signal adjustment, Kelly allocation, Sharpe scoring, and conditional
  purchase/hustle tools. Its broad per-node catches also substitute neutral-looking outputs.
- Bayesian, Kelly, Sharpe, Bayse, NLP sentiment, stress, and bias code is trading/market-signal
  oriented. Do not copy its trading verdicts, allocation math, or market data assumptions into
  student financial safety decisions.
- `brain/nlp/scorer.py` downloads/loads a sentiment model at import/use time and has hard-coded
  OAU/campus keyword weighting. It is not a general Nigerian opportunity or financial model.
- `brain/tools/spending_guard.py` returns prose verdicts based on a float-based student model,
  and does not replace KobIQ's date-aware deterministic affordability engine.
- `tests/test_brain.py` is an HTTP/demo smoke script with live endpoint assumptions and a hardcoded
  demo wallet; it is not evidence that the full Brain is production-ready.

### Newer ZELTA patterns worth adapting, not copying wholesale

- `financial_twin/twin.py` separates observed, inferred, external context, and simulated state;
  takes an explicit `as_of`; preserves unknowns; and requires evidence before simulation.
- `domain/money.py` uses integer minor units and rejects floats. KobIQ already has `Decimal`
  arithmetic and a shared money type; preserve its established conventions rather than migrate
  representations as part of this work.
- `ledger/normalise.py` documents deduplication, pending-to-posted replacement, reversals,
  own-account transfers, and explicit rejected-row reasons.
- `agent_tools/registry.py` validates strict Pydantic tool schemas and permissions before
  execution, uses read-only context, and emits redacted audit metadata.
- `agents/orchestrator.py` uses a fixed rule planner, separates tool facts from explanations,
  falls back to deterministic templates, and rejects unsupported numbers in model output.
- `llm/` has a provider interface, typed failures, bounded retries/circuit breaking, and
  metadata-only telemetry. This is a useful shape for an optional explanatory layer; it is not
  required to adopt LangGraph.
- `opportunities/engine.py` ranks caller-supplied, provenance-tagged opportunities; it does not
  invent listings. Eligibility filtering is separate from semantic ranking.
- ZELTA's own `providers/mono.py` explicitly states its API paths and field mapping are unverified,
  has `is_live=False`, and throws `NotConfigured` without credentials/transport. Its in-memory
  consent/audit implementations and Mono adapter are scaffolding, not a validated live
  integration. KobIQ's existing bank module is the integration boundary.

## Target architecture

```text
Authenticated API
  -> user-scoped context loader
      -> financial_profiles / payments / savings
      -> bank_connections (only connected + granted consent)
      -> approved opportunity catalogue (only with source terms)
  -> canonical, typed source records with timestamps/provenance
  -> validation, normalization, deduplication, conflict reporting
  -> deterministic finance engine
  -> Twin (observed | inferred | external context | simulated)
  -> Guardian / simulation / opportunity eligibility and ranking
  -> optional bounded explanation model over approved facts only
```

### Source and data lifecycle

- Keep internal source-of-truth data in the owning modules. Intelligence reads through scoped
  services/queries and does not duplicate or mutate those records.
- A new external record must carry stable source identity, source URL/provider, retrieval and
  publication/event timestamps where available, freshness, status, and a content hash or source
  reference sufficient for deduplication. Retain raw payloads only after explicit privacy,
  retention, and source-license review.
- Reject malformed, future-dated, duplicate, or contradictory records visibly; do not convert
  rejection or unavailable data into neutral values or success-shaped fallback facts.
- Model inference and external reporting stay distinct from observed facts and user statements.
- For any future durable polling, use an explicit worker/queue and idempotent jobs with retry
  limits; do not start an in-process scheduler per API replica.

### Decision and agent safety

- `engine.py` remains the only money-arithmetic authority. A forecasting model can provide an
  additional forecast distribution only after it is benchmarked; it cannot change Guardian's
  deterministic verdict.
- Eligibility uses explicit, testable predicates on source-provided fields. Similarity/ranking
  cannot make a hard eligibility claim.
- If an LLM is later enabled, it receives the minimum necessary approved facts, has no arbitrary
  tool execution or write permissions, cannot set financial facts, and is off by default until
  vendor/model privacy terms are accepted. Model output must be validated against a typed schema
  and factual numbers checked against engine outputs; deterministic responses remain available.
- Do not log prompts, raw bank data, access tokens, or provider exception contents.

## Model, inference, and provider research

Research was checked against official project/provider documentation on 2026-12-15. Pricing,
catalogue contents, quotas, hosting regions, and terms can change; re-check before procurement.
This is a candidate shortlist, not a claim of KobIQ-specific accuracy.

### Forecasting and anomaly candidates

| Candidate | Verified capabilities / license | KobIQ position |
|---|---|---|
| Amazon Chronos-3 | The Amazon Science project describes zero-shot univariate, multivariate, and covariate-informed forecasting, up to 32,768 context steps and 103 quantiles. The `amazon/chronos-3-tiny` model card lists Apache-2.0 and about 25M parameters (about 49.5 MB). | Best bounded first challenger for a future offline evaluation. Start with the small model, only on eligible, consented histories. Compare with seasonal-naive and KobIQ deterministic baselines; do not use its forecast as Guardian's money calculation. |
| Google TimesFM 2.5 / 3.0 | The official repository says TimesFM 2.5 is 200M parameters with up to 16k context and quantile support; code and weights through 2.5 are Apache-2.0. The repository says TimesFM 3.0 weights use a separate non-commercial license; production use of downloaded/self-hosted 3.0 weights is not permitted, while authorized Google Cloud services have separate terms. | 2.5 is a possible challenger after environment and accuracy evaluation. Exclude downloaded/self-hosted 3.0 weights from commercial production unless the license changes or the authorized hosted path is specifically approved. |
| BAAI BGE-M3 | The model card reports 1024-dimensional embeddings, >100 languages, dense/sparse/multi-vector retrieval, and up to 8192 tokens. | Possible opportunity-retrieval candidate after license verification and a labeled matching evaluation. Retrieval/reranking may order eligible listings, never infer eligibility. |
| PyOD / conventional anomaly detection | No package or trained model is in KobIQ's current dependency set. | Do not add a heavyweight detector before establishing a labeled use case and a simple statistical baseline. No outlier flag should alter money totals or suppress real transactions. |

### Open-weight language models and hosted inference

| Candidate | Officially documented facts | Operational conclusion |
|---|---|---|
| OpenAI GPT-OSS 20B / 120B | OpenAI describes Apache-2.0 open-weight models with tool use and Structured Outputs; the model card lists roughly 21B / 117B total parameters, with the 20B quantized model intended to fit about 16 GB and the 120B model requiring a single 80 GB GPU class. The model card says its native Harmony format is required and warns not to expose chain-of-thought. | Reasonable local/self-hosted explanation candidate after a safety and factuality evaluation. Do not expose internal reasoning. Hosting/serving footprint is material; no local model server currently exists in this backend. |
| Meta Llama 4 | Governed by Meta's Llama 4 Community License, Acceptable Use Policy, attribution conditions, and an additional license requirement for products above 700M monthly active users. | Not a permissive Apache/MIT substitute; legal review required before selection or distribution. |
| Google Gemma (versions vary) | Google's terms are version-specific and incorporate a Prohibited Use Policy; redistribution has notice/terms requirements. Gemma 4 has separate terms. | Review the exact version's terms before selection; do not describe all Gemma weights as Apache-licensed. |
| GroqCloud | Official docs provide an OpenAI-compatible API. Groq's data page says prompts/outputs are not retained by default except reliability/abuse monitoring (up to 30 days), with Zero Data Retention controls that disable retention-dependent features. | A possible low-latency hosted option, subject to current model, region, account-level ZDR controls, cost, and vendor review. Never send raw bank details. |
| Together AI | Official docs support OpenAI-compatible chat, function calling, and structured outputs. Its privacy docs state new organizations default to ZDR with prompt storage off; passthrough models are disabled while ZDR is on and have separate upstream handling. | A possible hosted candidate, but model-specific passthrough and routing must be checked before sending personal data. Price is model-specific and changes. |
| Cerebras Inference | Official API docs document chat completion and function calling. Model availability, throughput, quotas, and pricing depend on the current service/account. | Keep as an optional benchmark candidate, not an architectural dependency. Confirm account privacy and service limits before use. |
| Hugging Face Inference Providers | Official docs describe one API across multiple providers and model types, with provider routing/fallback; pricing is at provider rates. | Convenient for evaluation, but routing means privacy, retention, region, and contract review must apply to the selected upstream provider, not only the gateway. |

No hosted inference vendor, paid model, credentials, or data-retention configuration is selected or
enabled by this architecture. A stable internal provider interface is preferred over tying business
logic to any vendor SDK or OpenAI-compatibility quirks.

## Opportunity data provider research

- **Joporas:** its developer/API pages advertise REST endpoints for scholarships, jobs, grants,
  conferences, and internships, API-key authentication, and cursor pagination. The accessible docs
  did not establish full reuse/license terms, rate limits, uptime, deletion behavior, or a verified
  schema. No API key was used. Treat as a provider lead, not an approved source; obtain written
  terms and test credentials before implementation.
- **OpportunityHub (`opportunityhub.ng`):** its public terms say it summarizes third-party listings
  and explicitly prohibit scraping. No public API terms or API documentation were verified.
  Do not scrape it.
- **OpportunityLab (`opportunitylab.net`):** its terms prohibit automated collection without
  permission and prohibit republishing whole posts; they allow linking and short extracts. No
  API was verified. Do not scrape it or copy article text.
- **KobIQ opportunities:** continue to use only the existing moderated listings as KobIQ-owned
  data. Do not conflate this user-submitted system with a vetted external scholarship catalogue.

## Phased implementation plan

1. **Audit and architecture (complete):** inspect the current modules, source boundaries, routes,
   migrations, tests, and ZELTA; verify source/provider claims; record preserved components and
   safety rules.
2. **Data contracts and provenance:** implement typed ingestion/normalization boundaries and
   conservative validation for source records; avoid persisting unapproved raw payloads.
3. **Consent-aware internal data:** use the existing `bank_connections` rows only when user,
   connection, status, and consent checks pass. Preserve the current incomplete-history warning;
   do not include the current page-limited bank sample in full financial totals.
4. **Durable persistence and jobs (only if required by approved source use):** define retention,
   ownership, uniqueness/idempotency, and deletion first. Use a durable worker and retries, not
   request-lifetime jobs for recurring ingestion.
5. **Twin/Guardian integration:** add derived claims only with source status, as-of time, and
   uncertainty; keep money calculations in `engine.py`. Add focused tests for missing, stale,
   duplicate, contradictory, and consent-revoked data.
6. **Optional explanations/agent tools:** implement only after privacy/provider approval; use
   typed, least-privilege, read-only tools and safe deterministic fallback. Validate model output
   against known facts.
7. **Opportunity ingestion and matching:** proceed only with a documented API or written provider
   permission. Enforce eligibility predicates first, rank second, preserve source links/deadlines,
   and never invent listings.
8. **Forecast evaluation:** benchmark candidate models against deterministic baselines on
   consented, held-out data; report calibration and failure slices. Ship no model into a decision
   path unless it demonstrates measurable value and remains clearly labelled.
9. **Verification and delivery:** run focused tests, Ruff, mypy, migration checks, then available
   integration suites. Record actual passed/failed/blocked results, keep changes backend-only,
   and do not deploy or push.

## Baseline verification

- Branch: `work/intelligence-engine-20261215`; worktree was clean before documentation changes.
- Baseline non-integration pytest: **69 passed**, one Starlette deprecation warning.
- Baseline full pytest: **69 passed, 6 failed, 118 errors**. Integration setup could not connect
  to the PostgreSQL test service (`WinError 1225`); failures were database integration checks.
  No full integration behavior was established.
- The ZELTA checkout was inspected, not executed; no test result is claimed for it.
- No provider calls, opportunity API calls, live scraping, deployment, or financial transactions
  were performed.

## Primary references

- Amazon Chronos repository and model card: [Chronos forecasting](https://github.com/amazon-science/chronos-forecasting), [Chronos-3 tiny](https://huggingface.co/amazon/chronos-3-tiny).
- Google TimesFM repository/license notice: [google-research/timesfm](https://github.com/google-research/timesfm).
- BGE-M3 model card: [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3).
- OpenAI model facts: [GPT-OSS model card](https://huggingface.co/openai/gpt-oss-120b), [OpenAI release](https://openai.com/index/introducing-gpt-oss/).
- Meta and Google terms: [Llama 4 Community License](https://www.llama.com/llama4/license/), [Gemma Terms of Use](https://gemma.ai/resources/terms/).
- Hosted inference: [Groq OpenAI compatibility](https://console.groq.com/docs/openai), [Groq data handling](https://console.groq.com/docs/your-data), [Together compatibility](https://docs.together.ai/docs/inference/openai-compatibility), [Together privacy](https://docs.together.ai/docs/privacy-and-security), [Cerebras chat completions](https://inference-docs.cerebras.ai/api-reference/chat-completions), [Hugging Face Inference Providers](https://huggingface.co/docs/inference-providers).
- Opportunity sources: [Joporas developer API](https://joporas.com/developers/), [Joporas API docs](https://joporas.com/api/docs/), [OpportunityHub terms](https://opportunityhub.ng/terms.php), [OpportunityLab terms](https://opportunitylab.net/terms-and-conditions/).
