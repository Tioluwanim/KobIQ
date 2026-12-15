# Opportunity Engine

The existing opportunities module remains the catalogue and moderation source of truth.
`GET /api/v1/opportunities/recommendations` queries only current published listings through its
existing visibility rules, then ranks up to the 100 most recently published candidates using
deterministic overlap with the student's
available institution, study level and financial aim, category relevance, organiser verification
and deadline proximity.

Every result includes the original public listing, score, matched profile terms, missing profile
fields, source verification metadata, deadline and limitations. Eligibility is always
`NEEDS_REVIEW`: the existing free-text requirements do not support reliable hard filters. Benefits,
documents and application URLs remain null when the listing does not structure those fields.
Semantic embeddings, external source ingestion, duplicate merging and saved opportunities are
**NOT IMPLEMENTED**.

No external listings are invented or scraped. External feed candidates and permission findings
are recorded in [model-research.md](./model-research.md) and the project audit report.
