# Model and Provider Research

Research was collected from primary project/model/provider materials during the audit on
2026-12-15. Licences and catalogues can change; re-verify before procurement. No weights were
downloaded and no vendor credentials or live inference calls were used.

## Forecast candidates

| Candidate | Verified facts from project materials | Decision |
|---|---|---|
| Amazon Chronos-3 tiny (`amazon/chronos-3-tiny`) | Model card lists Apache-2.0, roughly 25M parameters, and quantile forecasting support in the Chronos family. | Candidate for offline zero-shot challenger only; not selected without KobIQ chronological evaluation. |
| Google TimesFM 2.5 | Official project materials describe a 200M model, context up to 16k and quantile support; code/weights through 2.5 are Apache-2.0. | Potential challenger after resource and quality evaluation. |
| Google TimesFM 3.0 self-hosted weights | Current repository notice specifies non-commercial terms for the weights. | Exclude self-hosting for commercial production absent new permission. |
| Naive, rolling median, seasonal naive | Implemented in KobIQ with Decimal arithmetic and chronological rolling-origin evaluation. | Current production baseline; selected by rolling-origin MAE. |

## Language models and providers

- GPT-OSS 20B/120B: model materials state Apache-2.0 open-weight licensing and structured/tool
  capabilities; hardware requirements are material. No checkpoint is installed or deployed.
- Llama 4: community license and acceptable-use conditions apply; not treated as Apache/MIT.
- Gemma: terms are version-specific; reviewed for exact model before use.
- Groq and Together document OpenAI-compatible endpoints. Their privacy, retention, routing,
  feature and model conditions differ; no service is configured.
- Hugging Face Inference Providers routes to upstream vendors, so data review must cover the
  selected provider, not only the gateway.
- Cerebras documents chat/function calling; current model list, quotas, price and account/privacy
  terms require re-check before evaluation.

No provider-independent LLM/embedding/reranking runtime is implemented. No prices or free-tier
claims are frozen into code; provider pricing and availability change. No prompt or user financial
data has been sent to an inference provider.

## Opportunity matching

The current `opportunity` catalogue contains moderated KobIQ listings and unstructured
requirements. Current implementation uses deterministic text overlap only. BGE-M3 and other
embedding/reranking candidates are not selected until eligibility is structured and a labeled
relevance dataset exists.

## External opportunity sources

- Joporas advertises a REST API, but the audit did not establish reuse terms, quotas or complete
  schema. No key was used.
- OpportunityHub public terms prohibit scraping.
- OpportunityLab terms require permission for automated collection.
- No external sources are collected; obtain permission and test contracts before integration.

Primary references: [Chronos repository](https://github.com/amazon-science/chronos-forecasting),
[Chronos tiny model card](https://huggingface.co/amazon/chronos-3-tiny),
[TimesFM](https://github.com/google-research/timesfm),
[GPT-OSS model card](https://huggingface.co/openai/gpt-oss-120b),
[Llama 4 license](https://www.llama.com/llama4/license/),
[Gemma terms](https://gemma.ai/resources/terms/),
[Groq data controls](https://console.groq.com/docs/your-data),
[Together privacy](https://www.together.ai/privacy).
