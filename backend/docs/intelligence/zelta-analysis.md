# ZELTA Brain Analysis

The audit inspected the read-only ZELTA checkout at commit `c5bcc2c`. The legacy `zelta_ai/brain/`
and supporting Twin, ledger, provider, agent-tool, LLM and opportunity modules were reviewed. The
checkout was not changed and its test suite was not run.

## Do not port

- The old Brain uses trading/news-oriented Bayes, Kelly, Sharpe and sentiment logic. Those are not
  appropriate as student-affordability rules.
- Its float coercions, fabricated default wallet, broad exception fallbacks and success-shaped
  error output are unsafe for KobIQ's source-of-truth financial decisions.
- Its campus-keyword sentiment model and demo tests do not establish opportunity relevance or
  production provider behavior.
- Its Mono adapter calls itself unverified/non-live; its in-memory consent/audit stores are not
  persistence evidence.

## Useful architectural ideas

- Separate observed, inferred, external and simulated states.
- Preserve explicit `as_of`, missing values and provenance.
- Keep tool schemas typed, permission-checked, read-only and bounded.
- Separate deterministic facts from generated explanations; verify generated numbers against
  source outputs.
- Make provider errors explicit and keep telemetry free of prompts and financial payloads.
- Rank opportunities only after eligibility and source checks; similarity must not establish
  eligibility.

KobIQ implements only deterministic internal events, narrow baselines, Guardian event review,
simulation persistence and transparent lexical opportunity ranking at this stage. No ZELTA code
was copied.
