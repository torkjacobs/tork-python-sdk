# Changelog

All notable changes to the Tork Governance Python SDK will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- **Default session id per client instance.** Each `Tork` instance generates one
  random `session_id`. `govern()` and `scan_tool_result()` record it on the
  receipt session context and, when an `api_key` is set, send it on
  `POST /api/v1/attestations`. A caller-supplied `session_id` always wins.
  `agent_id` and `session_turn` are still omitted unless the caller sets them.

## [0.28.0] - 2026-10-03

### Packaging
- **MIT `LICENSE` file now ships in the sdist and the wheel.** The package said
  MIT in its metadata but carried no licence text. Metadata moves to the PEP 639
  form (`license = "MIT"`, `license-files = ["LICENSE"]`, `License-Expression: MIT`);
  the deprecated licence classifier is removed. Build backend now needs
  `setuptools>=77`.
- **Signed provenance on PyPI.** New `.github/workflows/release.yml` publishes
  with Trusted Publishing (OIDC, no stored API token) and PEP 740 attestations,
  so each file on PyPI shows which repository and workflow built it. It checks
  that the release tag matches the version and that LICENSE is in both files.
- Project URLs now point at the real repository (`torkjacobs/tork-python-sdk`);
  the old `torknetwork/tork-governance-python` links returned 404.

### Added
- **Agent telemetry on the attestation request.** `govern(agent_id=..., agent_role=...,
  session_id=..., session_turn=...)` already accepted these and kept them on the local
  receipt, but they were never sent. When an `api_key` is set, the fields that are set
  are now included in the `POST /api/v1/attestations` body; unset fields are omitted, so a
  call that passes none is byte-identical to before. They are not added to the canonical
  JSON, so the fingerprint contract is unchanged. `session_turn` must be an `int`
  (`TypeError` otherwise; `bool` is rejected).
- `tests/test_pii_per_type_examples.py`: every declared PII type, in both the basic
  detector (10) and the regional detector (44), has a positive example it must flag and a
  negative example it must not. The tables are checked against the enums, so a type added
  without a case fails.
- `tests/test_agent_telemetry_fields.py`.

### Changed
- Declared PII types audited against live patterns: all 10 basic and all 44 regional
  types have a working pattern. None removed in this release (the three basic and five
  regional gaps were fixed in 0.26.0 and 0.26.1).

### Notes
- The attestation endpoint's field set is fixed server-side. If it rejects unknown keys,
  reporting for calls that set these fields will return `report.succeeded == False`; the
  local decision and receipt are unaffected. Not verified against production in this release.

## [0.27.0] - 2026-09-25

### Added
- **PII registry bundle 1.2.0 (24 countries, incl. AU TFN/ABN/Medicare).**
- **The country layer: 24 country profiles, 54 patterns, 20 check digits.** The
  detector no longer carries a hand-written, US-shaped pattern subset. The
  patterns, keywords, redaction labels and checksum gates are generated from the
  cloud's own country registry and consumed verbatim from the SDK bundle
  (`generated/sdk-registry`, `Registry-Version: 1.2.0`, content
  `cfd4f61ebaf45e74`). `tork_governance/detectors/pii_registry.py` is a
  byte-identical copy of the bundle's Python file. Countries covered: AU, US,
  GB, EU, AE, SA, NG, IN, JP, CN, KR, BR, CA, ZA, GH, IT, KE, MU, MX, MY, PK,
  SG, TH, ID. Bundle 1.2.0 adds Australia's TFN, ABN and Medicare number as
  `alwaysOn` patterns (rule 1a): they now run on every document regardless of
  country activation, closing the "AU bundle gap" — previously Australia's own
  country activation signals never fired for these three shapes, so the SDK
  detected an ACN or a +61 phone number and nothing else. TFN and ABN gate on a
  required checksum with a near-miss fallback; Medicare's checksum is advisory
  only and never rejects a match. `tork_governance/detectors/pii_country.py`
  now runs the bundle's `always_on` patterns first, before the activated
  country patterns, per rule 1a.
- New module `tork_governance.detectors.pii_country`, implementing the seven
  rules the bundle's README marks **SDK**: activation, regex, the keyword gate
  (asymmetric 60/40 substring, symmetric 60 whole-word), the checksum gate,
  supersession, the near-miss fallback, the column-header verdict and the
  nearest-label veto. Everything -- every window, every keyword list, the
  activation signals, the country map, the table constants and the reference
  labels -- is read off the bundle; nothing is hard-coded here.
- New module `tork_governance.detectors.pii_checksums`: twenty check digits,
  the nine `kind: "custom"` ones ported by hand from
  `landing/lib/pii/checksums.ts`, each verified against the issuing authority's
  own worked example where one is published.
- Exported additively from `tork_governance.detectors`: `detect_country_pii`,
  `detect_country_pii_with_ranges`, `infer_regions`, `patterns_for_regions`,
  `apply_redactions`, `CountryPIIMatch`, `CHECKSUM_FUNCTIONS`,
  `TORK_PII_PATTERNS`, `TORK_PII_COUNTRIES`, `TORK_PII_SIGNALS`,
  `TORK_PII_REGISTRY_VERSION`, `TORK_PII_CONTENT_HASH`. Nothing was removed or
  renamed; `TORK_PII_DETECTOR=basic` still selects the old path.

### Notes
- Every regex is compiled once at import, not per call, as the bundle's
  per-SDK guidance asks.
- Parity is measured against the cloud's own golden snapshot, not against this
  implementation: 2,092 inputs, every country-corpus sentence for all 249 ISO
  jurisdictions plus the whole 1,523-line business false-positive corpus. The
  country layer reproduces the cloud on all of them except where a layer this
  bundle deliberately excludes claimed the span, and the fixture records every
  such case with its cause rather than hiding it.
- Checksums the issuing authority does not publish stay **advisory** and never
  reject a match: `ca_sin`, `emirates_id`, `de_tax_id`, `kr_rrn`,
  `sa_national_id`. Korea stopped issuing check digits on 20 Oct 2020.
- Still cloud-only, by design: the universal (L0) patterns, the slot, context,
  gravity and name layers, industry profiles and org configuration.
- **Indonesia is the country 1.1.0 added, and it is the one that proves the
  whole-word rule.** `id_nik`'s only short spellings -- NIK, KTP, NPWP -- are
  `wholeWordKeywords`, not ordinary keywords, because `nik` sits inside
  *teknik*, *elektronik*, *klinik* and *pabrik*. Matching them by substring
  would open the gate on an Indonesian sales ledger; matching them on a word
  boundary catches "NIK 3171010101900001" and leaves *teknik* alone.
- **FLAGGED, upstream: bundle 1.1.0 cannot detect Australia's TFN, ABN or
  Medicare number.** `checksums.json` declares `au_tfn` and `au_abn` as
  `requiredBy` and `au_medicare` as `advisoryFor` patterns of those names, and
  `patterns` ships none of them -- the AU profile carries only `au_acn` and
  `au_phone_intl`. The cloud detects all three. This is a recall gap no SDK can
  close from the bundle; the six parity cases it costs are recorded in the
  fixture as `BUNDLE GAP`.
- 3210 tests pass (2451 before this release).

## [0.26.1] - 2026-09-02

### Fixed
- **SDK-PYTHON-REGIONAL-DETECTOR-DECLARES-FIVE-TYPES-WITH-NO-PATTERN.** The
  regional `PIIType` enum (`tork_governance.detectors.pii_patterns`, the
  runtime default since 0.26.0) declared 5 values with no pattern in any
  per-region dict — `address`, `name`, `phone_generic`, `ssn_no_dashes`,
  `url_with_pii` were listed in `get_supported_types()`'s vocabulary but
  could never actually match. Resolved each on its own merits: `name` and
  `address` were removed (free text needs an NER model, not a regex — a
  low-precision pattern here would be worse than none). `ssn_no_dashes` was
  also removed: the existing `ssn` pattern's separators are already
  optional, so it already matches unformatted 9-digit input; a duplicate
  type for the identical span doesn't add coverage and corrupts
  `PIIDetector.redact()`'s reversed-replacement loop, which assumes matches
  don't share a span (confirmed today as a rare `ssn`/`tfn` checksum
  coincidence — `ssn_no_dashes` would have made it routine). `phone_generic`
  and `url_with_pii` got real keyword-gated patterns, in the same style as
  `bank_account`/`mrn`/`patient_id`. The regional detector now declares 44
  types, all with patterns. `tests/test_pii_type_parity.py` now enforces
  full pattern coverage, with no exceptions list, for **both** the basic and
  regional `PIIType` enums. README's regional type table and total
  regenerated accordingly.

## [0.26.0] - 2026-09-02

### Fixed
- **SDK-PYTHON-PII-DETECTOR-DROPS-THREE-DECLARED-TYPES.** `PIIType` declared
  10 values but `PII_PATTERNS` only had regexes for 7 — `passport`,
  `drivers_license`, and `bank_account` passed through `govern()` and
  `scan_tool_result()` completely unflagged and unmasked. Added the three
  missing patterns, ported verbatim from `tork-js-sdk/src/pii.ts`'s
  `PII_PATTERNS` (same regex sources, same redaction labels, only the `/g`
  flag dropped). A new parity test asserts every `PIIType` has a pattern and
  that fixtures shared with the JS `detectPII` test suite produce the same
  type labels in both SDKs.

### Changed
- **DECIDED-SDK-REGIONAL-DETECTOR-IS-THE-RUNTIME-PATH.** `Tork.govern()` and
  `Tork.scan_tool_result()` now default to the regional, checksum-validated
  detector (`tork_governance.detectors.pii_patterns`, 42 types across
  US/AU/EU/UK + universal/financial/healthcare/biometric) instead of the
  original 10-type detector — previously that detector was exercised only by
  its own direct tests and never wired into the governed path. Set
  `detector="basic"` (`Tork(detector=...)`, `TorkConfig(detector=...)`, or
  the `TORK_PII_DETECTOR=basic` env var) to restore the original 10-type
  detector's behavior exactly. The module-level `detect_pii()` function is
  unchanged and stays on the basic detector regardless of this setting.
  Masking keeps the existing `[TYPE_REDACTED]` convention. See the README's
  PII Detection section for the full regional type list and a note for
  other-language SDK ports on what "parity" now means given Python's wider
  vocabulary.

## [0.23.0] - 2026-07-16

### Changed
- **`api_key` now emits a `UserWarning` when provided.** This SDK has always
  been on-device only: the `api_key` accepted by `TorkConfig`, `Tork(...)`, and
  every adapter that forwards one was never read, never authenticated, and no
  data was ever sent to tork.network. Receipts are generated in local memory
  and are not persisted to the tork.network dashboard. Previously this failed
  silently — a bogus key behaved identically to a real one and the dashboard
  simply stayed empty. This release does not add cloud support; it discloses
  that there isn't any. The warning fires once per process, points at the
  caller's line (`stacklevel`), and directs users to `@torknetwork/sdk` (Node)
  or the Tork REST API for cloud governance with persisted receipts.
- Docstrings corrected to stop implying `api_key` is used: `TorkConfig`
  attribute docs, the LangChain `create_governed_chain` Args entry, the
  Django `TORK_API_KEY` settings examples, and adapter usage examples
  (OpenClaw, Cloudflare Agents, Dapr Agents, CAMEL-AI, Atomic Agents,
  AutoAgent) that constructed wrappers with `api_key="tork-key"`.

### Added
- `tests/test_api_key_warning.py` — coverage for warn-on-key, no-warn-without-key,
  once-per-process behaviour, and adapter inheritance of the warning.

## [0.22.0] - 2026-07-16

> **Note on version numbering:** 0.20.1, 0.20.2, and 0.21.0 were internal version
> bumps that were never published to PyPI. This release consolidates everything
> since the last published release (0.20.0) into a single 0.22.0 release — there
> is no published 0.21.0.

### Security
- **Behaviour change: raw PII is never exposed in governance results.** Two public surfaces are affected:
  - **`PIIMatch.value`** is now always the literal string `'[REDACTED]'` — it no longer contains the raw matched PII text. To inspect what was caught, use `match.type` together with `match.start_index` / `match.end_index` to locate the match in your own copy of the original input; do not read `match.value`.
  - **`Tork.govern()` output** is now always the redacted text whenever PII is found, regardless of the configured action. Previously only `REDACT` returned redacted text — `DENY`, `ESCALATE`, and `HASH` returned the raw input unchanged in `result.output`.
  - Callers that log, display, or persist `result.output` or `match.value` could previously leak raw PII; upgrading is strongly recommended.

### Added

#### Regional & Industry PII Profiles (PII v1.1)
- **govern(region=...)** — Activate regional PII profiles per call (e.g. `["ae", "in"]`)
- **govern(industry=...)** — Activate an industry profile per call (e.g. `"healthcare"`, `"finance"`, `"legal"`)
- **GovernanceResult.region** / **GovernanceResult.industry** — Profiles echoed on the result

#### Agent/Session Context Fields
- **SessionContext** — New dataclass with `agent_id`, `agent_role`, `session_id`, `session_turn` for multi-agent governance tracking
- **govern(agent_id=..., agent_role=..., session_id=..., session_turn=...)** — Context accepted per call
- **Receipt.session_context** / **GovernanceResult.session_context** — Context carried on receipts and results

#### LangGraph Adapter
- **TorkLangGraphMiddleware** — Graph-level governance wrapper
- **TorkGovernedNode** — Node-level governance decorator
- **govern_graph_invoke** / **govern_graph_stream** — Invocation decorators
- Full support for LangGraph state machine patterns

#### Google ADK Adapter
- **TorkADKAgent** — Governed agent wrapper
- **TorkADKCallback** — ADK callback integration
- **govern_adk_tool** / **govern_adk_run** — Tool and run decorators
- Full support for Google ADK tool and agent patterns

#### Anthropic Agent SDK Adapter
- **TorkAnthropicAgent** — Governed agent wrapper
- **TorkAnthropicToolWrapper** — Tool governance wrapper
- **govern_agent_turn** / **govern_tool_use** — Turn and tool decorators
- Full support for Anthropic message format and streaming

#### Agno Adapter (ex-Phidata)
- **TorkAgnoAgent** — Governed agent wrapper
- **TorkAgnoTeam** — Multi-agent team governance
- **govern_agno_tool** / **govern_agno_run** — Tool and run decorators
- Full support for Agno multi-agent patterns

#### Smolagents Adapter (HuggingFace)
- **TorkSmolAgent** — Governed agent wrapper
- **TorkSmolTool** — Tool governance wrapper
- **govern_smol_run** / **govern_smol_tool** — Run and tool decorators
- Support for CodeAgent and ToolCallingAgent patterns

#### AWS Strands Agents Adapter
- **TorkStrandsAgent** — Governed agent wrapper
- **TorkStrandsToolWrapper** — Tool governance wrapper
- **govern_strands_invoke** / **govern_strands_tool** — Invocation decorators
- Full support for AWS Bedrock agent patterns

#### Cloudflare Agents Adapter (Tier 2)
- **TorkCloudflareAgent** / **GovernedCloudflareAgent** — Governed agent wrappers
- **TorkCloudflareToolWrapper** — Tool governance wrapper
- **cloudflare_governed** — Decorator for existing code

#### AutoAgent Adapter (Tier 2)
- **TorkAutoAgent** / **GovernedAutoAgentInstance** — Governed agent wrappers
- **autoagent_governed** — Decorator for existing code

#### CAMEL-AI Adapter (Tier 2)
- **TorkCAMELAgent** / **GovernedCAMELAgentInstance** — Governed agent wrappers
- **GovernedCAMELSession** — Multi-agent role-playing session governance
- **camel_ai_governed** — Decorator for existing code

#### Atomic Agents Adapter (Tier 2)
- **TorkAtomicAgent** / **GovernedAtomicAgentInstance** — Governed agent wrappers
- **TorkAtomicToolWrapper** — Tool governance wrapper
- **atomic_governed** — Decorator for existing code

#### Dapr Agents Adapter (Tier 2)
- **TorkDaprAgent** / **GovernedDaprAgentInstance** — Governed agent wrappers
- **TorkDaprWorkflow** — Workflow-level governance
- **dapr_governed** — Decorator for existing code

#### OpenClaw Adapter (Tier 2)
- **TorkOpenClawAgent** / **GovernedOpenClawInstance** — Governed agent wrappers
- **TorkOpenClawPipeline** — Pipeline-level governance
- **openclaw_governed** — Decorator for existing code

#### Letta Adapter (Tier 3)
- **LettaAdapter** — Governance adapter
- **GovernedLettaAgent** — Governed agent wrapper

#### ControlFlow Adapter (Tier 3)
- **ControlFlowAdapter** — Governance adapter
- **GovernedControlFlowTask** / **GovernedControlFlowFlow** — Task and flow governance

#### Dynamiq Adapter (Tier 3)
- **DynamiqAdapter** — Governance adapter
- **GovernedDynamiqNode** / **GovernedDynamiqWorkflow** — Node and workflow governance

#### Floki Adapter (Tier 3)
- **FlokiAdapter** — Governance adapter
- **GovernedFlokiAgent** — Governed agent wrapper

#### Qwen Agent Adapter (Tier 3)
- **QwenAgentAdapter** — Governance adapter
- **GovernedQwenAgent** — Governed agent wrapper

#### Langroid Adapter (Tier 3)
- **LangroidAdapter** — Governance adapter
- **GovernedLangroidAgent** / **GovernedLangroidTask** — Agent and task governance

### Changed
- 18 new framework adapter modules in this release, taking the adapter total to 136

## [0.17.0] - 2026-02-02

### Added

#### n8n AI Adapter
- **TorkN8nWebhook** - Governed webhook handler
  - Handle incoming webhook requests with PII governance
  - Configurable text field detection
  - Response governance for outgoing data
  - Receipt tracking for audit

- **TorkN8nNode** - Custom n8n node execution wrapper
  - Execute workflow items with governance
  - Process n8n item json data recursively
  - Output processing with governance
  - Compatible with n8n item structure

- **TorkN8nAIChain** - AI chain processor for LLM operations
  - Chat completions with message governance
  - Completion requests with prompt governance
  - Response processing and governance
  - Model configuration support

- **AsyncTorkN8nAIChain** - Async version of AI chain
  - Async chat and completion methods
  - Async response processing
  - Full governance support

- **n8n_governed** - Decorator for workflow functions
  - Wrap existing n8n functions with governance
  - Automatic n8n items array handling
  - Configurable text fields

- **create_n8n_governance_node** - Generate n8n node definition
  - Ready-to-use n8n node configuration
  - Multiple operation modes (Govern Text, Govern All, Check Only)
  - Configurable governance actions (redact, hash, block)
  - Receipt inclusion option

- **N8nGovernanceResult** - Result container
  - Structured output for n8n workflows
  - JSON serialization support
  - Timestamp and metadata tracking

---

## [0.16.0] - 2026-02-01

### Added

#### NeMo Guardrails Adapter
- **TorkNeMoRails** - Governed NeMo Guardrails wrapper
  - Async generate with input/output governance
  - Sync wrapper for non-async contexts
  - Block-on-PII option for strict enforcement

- **TorkNeMoAction** - Action server integration
  - govern_input/govern_output actions
  - check_pii action for detection without modification
  - Ready for NeMo action server registration

- **tork_input_rail** / **tork_output_rail** - Rail functions
  - Drop-in rail functions for Colang flows
  - Configurable blocking behavior
  - Receipt tracking for audit

- **register_tork_actions** - Register with existing Rails
  - Add Tork governance to any LLMRails instance
  - No config modification required

- **TORK_COLANG_TEMPLATE** - Ready-to-use Colang flows
  - Pre-built flows for input/output governance
  - Sensitive info detection patterns
  - Customizable bot responses

#### Mistral SDK Adapter
- **TorkMistralClient** - Governed sync client
  - Chat completions with PII governance
  - Streaming support via chat_stream
  - Embeddings with input governance

- **AsyncTorkMistralClient** - Governed async client
  - Async chat and embeddings
  - Full governance support

- **mistral_governed** - Decorator for existing code
  - Wrap existing Mistral API calls
  - Configurable input/output governance

#### Groq SDK Adapter
- **TorkGroqClient** - Governed sync client
  - Chat completions with PII governance
  - Streaming support via chat_stream
  - Whisper audio transcription with output governance

- **AsyncTorkGroqClient** - Governed async client
  - Async chat and transcription
  - Full governance support

- **groq_governed** - Decorator for existing code
  - Wrap existing Groq API calls
  - Configurable input/output governance

#### Together AI SDK Adapter
- **TorkTogetherClient** - Governed sync client
  - Chat completions with PII governance
  - Streaming support via chat_stream
  - Legacy completions API support
  - Embeddings with input governance

- **AsyncTorkTogetherClient** - Governed async client
  - Async chat, completions, and embeddings
  - Full governance support

- **together_governed** - Decorator for existing code
  - Wrap existing Together AI API calls
  - Configurable input/output governance

#### Replicate SDK Adapter
- **TorkReplicateClient** - Governed sync client
  - Run predictions with PII governance
  - Streaming support
  - Predictions create/get API

- **AsyncTorkReplicateClient** - Governed async client
  - Async run and stream
  - Full governance support

- **replicate_governed** - Decorator for existing code
  - Wrap existing Replicate API calls
  - Automatic text field detection

---

## [0.15.0] - 2026-02-01

### Added

#### Dify Adapter
- **TorkDifyNode** - Dify workflow node for PII governance
  - Custom node integration for Dify workflows
  - Automatic PII detection and redaction
  - Governance receipts for audit trails
  - Schema export for Dify node registration

- **TorkDifyHook** - Webhook/API hook for Dify
  - Intercepts API calls to/from Dify
  - Governs chat messages, completion requests and responses
  - Request and response governance options

- **TorkDifyApp** - Full Dify application wrapper
  - Wraps entire Dify apps with governance
  - Chat method with input/query governance
  - Receipt tracking for all interactions

- **dify_governed** - Decorator for Dify workflow functions
  - Simple decorator-based governance
  - Configurable input/output governance

---

## [0.14.0] - 2026-02-01

### Added

#### Hugging Face Transformers Adapter
- **TorkHFPipeline** - Governed Hugging Face pipeline wrapper
  - Wraps any HF pipeline (text-generation, summarization, translation, etc.)
  - Automatic PII detection and redaction in inputs and outputs
  - Batch processing support
  - Governance receipts for all operations
  - Streaming support for text generation

- **TorkHFModel** - Governed model wrapper
  - Wraps AutoModel, AutoModelForCausalLM, and other model types
  - Input/output governance for forward pass and generate
  - Tokenizer integration for automatic text governance

- **TorkHFTokenizer** - Governed tokenizer wrapper
  - Wraps AutoTokenizer for encode/decode governance
  - PII detection during encoding/decoding
  - Batch encoding support with governance

- **Convenience Functions**
  - `govern_generate()` - Govern text generation from any model
  - `govern_pipeline()` - Govern any pipeline operation
  - `govern_inference()` - Govern model inference

- **Decorator**
  - `@huggingface_governed` - Add governance to any HF function

### Changed
- Total Python adapters increased from 49 to 50
- Total adapters across all SDKs: 74 (was 73)
- Version bump to 0.14.0

## [0.13.0] - 2026-02-01

### Added

#### New LLM Provider SDK Adapters (6 new)
- **OpenAI SDK adapter** - Direct OpenAI SDK governance
  - `TorkOpenAIClient` - Governed OpenAI client wrapper
  - `govern_chat_completion` / `govern_completion` / `govern_embedding` - Convenience functions
  - Streaming support for chat completions
  - Automatic PII redaction in prompts, responses, function calls
  - Governance receipts attached to all operations

- **Anthropic SDK adapter** - Direct Claude SDK governance
  - `TorkAnthropicClient` - Governed Anthropic client wrapper
  - `govern_message` / `govern_anthropic_completion` - Convenience functions
  - Content block handling for Claude's response format
  - Automatic PII redaction in messages and completions
  - Governance receipts for all API calls

- **Google Gemini adapter** - Google Generative AI governance
  - `TorkGeminiClient` - Governed Gemini client wrapper
  - `TorkGeminiChat` - Governed chat session
  - `govern_generate_content` / `govern_gemini_chat` / `govern_gemini_embedding` - Convenience functions
  - Multi-modal content support (text, images)
  - Automatic PII redaction in prompts and responses

- **AWS Bedrock adapter** - Amazon Bedrock governance
  - `TorkBedrockClient` - Governed Bedrock client wrapper
  - `govern_invoke_model` / `govern_converse` - Convenience functions
  - Model-specific body handling (Claude, Titan, Llama)
  - Automatic PII redaction in request/response bodies
  - Governance receipts for all invocations

- **Azure OpenAI adapter** - Azure OpenAI Service governance
  - `TorkAzureOpenAIClient` - Governed Azure OpenAI client wrapper
  - `govern_azure_chat_completion` / `govern_azure_completion` / `govern_azure_embedding` - Convenience functions
  - Deployment name support
  - Streaming support for chat completions
  - Automatic PII redaction in prompts and responses

- **Cohere SDK adapter** - Cohere API governance
  - `TorkCohereClient` - Governed Cohere client wrapper
  - `govern_cohere_chat` / `govern_cohere_generate` / `govern_cohere_embed` / `govern_cohere_rerank` - Convenience functions
  - Support for chat, generate, embed, rerank, and classify operations
  - Automatic PII redaction in messages, documents, texts
  - Governance receipts for all operations

### Changed
- Total Python adapters increased from 43 to 49
- Total adapters across all SDKs: 73 (was 67)
- Version bump to 0.13.0

## [0.12.0] - 2026-02-01

### Added

#### New LLM Observability Adapters (4 new)
- **Phoenix adapter** - Arize Phoenix open-source LLM observability governance
  - `TorkPhoenixClient` - Governed client wrapper
  - `govern_log_traces` / `govern_log_spans` - Trace and span governance
  - Automatic PII redaction in inputs, outputs, metadata, attributes
  - Governance receipts for all operations

- **Portkey adapter** - Portkey AI gateway governance
  - `TorkPortkeyClient` - Governed client wrapper
  - `govern_completion` / `govern_log` - Completion and logging governance
  - Support for virtual keys and caching
  - Automatic PII redaction in prompts, responses
  - Governance receipts attached to requests

- **PromptLayer adapter** - PromptLayer prompt management governance
  - `TorkPromptLayerClient` - Governed client wrapper
  - `govern_log_request` / `govern_track_prompt` - Request and prompt tracking
  - Automatic PII detection in prompts, responses, tags, metadata
  - Governance receipts for all logging operations

- **Humanloop adapter** - Humanloop prompt optimization governance
  - `TorkHumanloopClient` - Governed client wrapper
  - `govern_log` / `govern_feedback` - Logging and feedback governance
  - Automatic PII redaction in prompts, completions, feedback
  - Governance receipts for all operations

### Changed
- Total Python adapters increased from 39 to 43
- Total adapters across all SDKs: 67 (was 63)
- Version bump to 0.12.0

## [0.11.0] - 2026-02-01

### Added

#### New Observability/Monitoring Adapters (4 new)
- **Helicone adapter** - Helicone LLM observability governance
  - `TorkHeliconeClient` - Governed client wrapper
  - `govern_log_request` / `govern_log_response` - Request/response logging
  - Automatic PII redaction in prompts, completions, metadata
  - OpenAI proxy mode support
  - Governance receipts attached to logs

- **Weights & Biases adapter** - W&B experiment tracking governance
  - `TorkWandbRun` - Governed run wrapper
  - `TorkWandbCallback` - LangChain callback handler
  - `govern_log` / `govern_table` - Metric and table logging
  - Automatic PII detection in experiment data, configs, artifacts
  - Governance receipts for all logging operations

- **Arize adapter** - Arize ML observability governance
  - `TorkArizeClient` - Governed client wrapper
  - `govern_log_prediction` / `govern_log_embedding` - Prediction logging
  - Automatic PII detection in features, predictions, tags
  - Batch logging support with governance

- **Langfuse adapter** - Langfuse LLM analytics governance
  - `TorkLangfuseClient` - Governed client wrapper
  - `TorkLangfuseCallback` - LangChain callback handler
  - `govern_trace` / `govern_generation` / `govern_score` - Trace operations
  - Automatic PII redaction in inputs, outputs, metadata
  - Governance receipts attached to traces

### Changed
- Total Python adapters increased from 35 to 39
- Total adapters across all SDKs: 63 (was 59)
- Version bump to 0.11.0

## [0.10.0] - 2026-02-01

### Added

#### New Vector DB Adapters (3 new)
- **Weaviate adapter** - Weaviate vector database governance
  - `TorkWeaviateClient` - Governed client wrapper
  - `TorkWeaviateCollection` - Governed collection operations
  - `govern_add` / `govern_query` / `govern_batch` - Convenience functions
  - Automatic PII detection in document content and metadata
  - Sync and async support

- **Qdrant adapter** - Qdrant vector database governance
  - `TorkQdrantClient` - Governed client wrapper
  - `govern_upsert` / `govern_search` / `govern_scroll` - Convenience functions
  - Automatic PII detection in payloads
  - Batch operations with governance

- **Milvus adapter** - Milvus vector database governance
  - `TorkMilvusClient` - Governed client wrapper
  - `TorkMilvusCollection` - Governed collection operations
  - `govern_insert` / `govern_search` / `govern_query` - Convenience functions
  - Automatic PII detection in fields

#### New Observability Adapter (1 new)
- **LangSmith adapter** - LangSmith tracing governance
  - `TorkLangSmithClient` - Governed client wrapper
  - `TorkTracerCallback` - LangChain callback for governed traces
  - `govern_log_run` / `govern_feedback` - Convenience functions
  - Automatic PII redaction in traces, inputs, outputs
  - Governance receipts attached to traces

### Changed
- Total Python adapters increased from 31 to 35
- Total adapters across all SDKs: 59 (was 55)
- Version bump to 0.10.0

## [0.9.0] - 2026-02-01

### Added
- All SDK documentation synced across Python, JavaScript, Ruby, Go, Rust, and Java
- 55 total framework adapters across all SDKs:
  - **Python SDK**: 31 AI framework adapters (LangChain, CrewAI, AutoGen, OpenAI, LiteLLM, Ollama, vLLM, ChromaDB, Pinecone, and more)
  - **JavaScript SDK**: 8 adapters (Express, Fastify, Koa, Hono, Hapi, Next.js, LangChain.js, NestJS)
  - **Ruby SDK**: 2 adapters (Rails, Grape)
  - **Go SDK**: 4 adapters (Gin, Echo, Fiber, Chi)
  - **Rust SDK**: 3 adapters (Actix-web, Axum, Rocket)
  - **Java SDK**: 3 adapters (Spring Boot, Quarkus, Micronaut)

### Changed
- Version bump to 0.9.0 (approaching stable 1.0 release)
- Production-ready status for all adapters

## [0.3.0] - 2026-01-31

### Added

#### New AI Framework Adapters (9 new)
- **LiteLLM adapter** - Unified interface for 100+ LLMs with governance
  - `TorkLiteLLMCallback` - Callback handler for completion calls
  - `TorkLiteLLMProxy` - Governed client wrapper
  - `govern_completion` / `agovern_completion` - Convenience functions
  - Streaming support

- **NeMo Guardrails adapter** - NVIDIA guardrails integration
  - `TorkNeMoAction` - Custom action for Colang flows
  - `TorkRailsConfig` - Wrapper for RailsConfig
  - `TorkNeMoMiddleware` - Middleware for LLMRails
  - Colang flow definitions included

- **Ollama adapter** - Local LLM governance
  - `TorkOllamaClient` - Governed sync client
  - `AsyncTorkOllamaClient` - Governed async client
  - `govern_generate` / `govern_chat` - Convenience functions
  - Streaming support for generate and chat

- **vLLM adapter** - High-throughput LLM serving governance
  - `TorkVLLMEngine` - Governed vLLM wrapper
  - `AsyncTorkVLLMEngine` - Async engine support
  - `TorkSamplingParams` - Sampling params with governance options
  - Batch generation support

- **ChromaDB adapter** - Vector database governance
  - `TorkChromaClient` - Governed client wrapper
  - `TorkChromaCollection` - Governed collection
  - `govern_add` / `govern_query` - Convenience functions
  - Document and metadata governance

- **Pinecone adapter** - Managed vector database governance
  - `TorkPineconeIndex` - Governed index wrapper
  - `TorkPineconeClient` - Governed client
  - `govern_upsert` / `govern_query` - Convenience functions
  - Configurable text metadata key detection

- **Guardrails AI adapter** - Validator integration (already existed, now documented)
  - `TorkValidator` - Guardrails AI validator
  - `TorkGuard` - Wrapped guard with governance
  - `TorkRail` - Custom Rail specification

- **Dify adapter** - Workflow governance (already existed, now documented)
  - `TorkDifyNode` - Workflow node for Dify
  - `TorkDifyHook` - API hook integration
  - `TorkDifyApp` - Full app wrapper

### Changed
- Total AI adapters increased from 27 to 31
- Improved async support across all adapters
- Enhanced receipt tracking with `receipts` property on all adapters
- Version bump to 0.3.0

## [0.2.0] - 2026-01-31

### Added
- **Comprehensive Test Suite** - 937 tests total (786 PII/compliance + 151 core/adapter tests)
- **Core Module Tests** (67 tests)
  - PIIType and GovernanceAction enum tests
  - Dataclass tests (PIIMatch, PIIResult, Receipt, GovernanceResult, TorkConfig)
  - Utility function tests (detect_pii, redact_pii, hash_text, generate_receipt_id)
  - Tork class comprehensive tests (govern, get_stats, reset_stats)
  - Edge case and error handling tests
- **Adapter Tests** (84 tests)
  - Import and instantiation tests for all 27 framework adapters
  - LangChain, CrewAI, AutoGen, OpenAI Agents SDK
  - FastAPI, Django, Flask, Starlette
  - MCP (Model Context Protocol)
  - LlamaIndex, Semantic Kernel, Haystack
  - Pydantic AI, DSPy, Instructor, Guidance, LMQL, Outlines, Marvin
  - SuperAGI, MetaGPT, BabyAGI, AgentGPT
  - Flowise, Langflow, Guardrails AI, Dify
- **GitHub Actions CI/CD Workflow**
  - Multi-Python version testing (3.10, 3.11, 3.12)
  - Code coverage reporting with Codecov
  - Compliance matrix validation gates
  - Test summary in GitHub Actions

### Changed
- **Code Coverage Improvement**
  - `pii_patterns.py`: 90% coverage
  - `core.py`: 100% coverage (up from 55%)

### Fixed
- Custom pattern detection now properly accessible via `result.pii.redacted_text`

## [0.1.0] - 2026-01-15

### Added
- Initial release of Tork Governance Python SDK
- Core governance functionality with `Tork` class
- PII detection for 50+ patterns across 7 regions
- PII redaction with configurable replacement tokens
- Cryptographic receipts with SHA256 hashing
- Support for 8 compliance frameworks:
  - GDPR, HIPAA, PCI-DSS, SOC 2
  - CCPA/CPRA, FERPA, GLBA, COPPA
- 27 framework adapters for seamless integration
- Zero external dependencies for core functionality
- On-device processing (no data leaves your infrastructure)

### Framework Adapters
- **AI Agent Frameworks**: LangChain, CrewAI, AutoGen, OpenAI Agents SDK
- **Web Frameworks**: FastAPI, Django, Flask, Starlette
- **LLM Tools**: LlamaIndex, Semantic Kernel, Haystack
- **Structured Output**: Pydantic AI, DSPy, Instructor, Guidance, LMQL, Outlines, Marvin
- **Agent Orchestration**: SuperAGI, MetaGPT, BabyAGI, AgentGPT
- **Visual Builders**: Flowise, Langflow
- **Other**: MCP, Guardrails AI, Dify
