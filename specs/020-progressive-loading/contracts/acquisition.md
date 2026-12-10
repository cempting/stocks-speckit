# Contract: Bounded Active-View Acquisition

- Request only data needed by the active view and explicitly requested evidence. Deduplicate
  compatible symbols and use stable batches no larger than five for selected-provider history.
- Maintain at most one concurrent yfinance download per application process, with explicit
  10-second downloader timeout. Honor the existing configured retry limit of zero to two,
  at most three attempts, and delays of 0.5 then 1 second for eligible transient failures.
  Fail explicit invalid configuration rather than silently changing it.
- If a classified response includes `Retry-After`, never retry before that interval. If the
  required wait exceeds 10 seconds or no retry attempts remain, stop and expose the condition;
  do not substitute a shorter wait. There is no separate total waiting-time budget across
  retries. If inspectable headers confirm the instruction is absent, use the conservative
  bounded delay policy. For a known rate-limit failure with unavailable response headers,
  stop automatic retries and expose the failure. For other classified retryable failures with
  no visible instruction, stop when an exposed mapping is empty and another is inaccessible;
  use the default delay when no mapping is inspectable. If a valid instruction is visible
  but another exposed mapping is inaccessible, stop automatic retries for known rate limits;
  for other classified retryable failures, honor the visible instruction within the existing
  limits. Follow feature 019's rules for
  inspecting exposed exception and response mappings, conflicting waits, HTTP-dates and
  unreadable instructions.
- Apply bounded concurrency, timeout and retry rules to other active-view remote operations;
  document their differences and observe actual application-controlled calls. A library may
  make multiple internal HTTP requests for one invocation: do not claim those are measured or
  governed unless instrumentation proves it.
- A failed batch does not automatically fan out to individual retries. Retain independently
  successful items and identify failed or ambiguous items without diagnosing unsupported
  causes. A deliberate single-symbol diagnostic follows feature 019's reviewed rules.
- Cache by provider, normalized complete request symbols, date range and all relevant
  parameters. Preserve TTLs, atomic publication and targeted refresh; never cache failed
  results as success. Stable batch composition and exact-request reuse must yield zero new
  remote calls for an unchanged fresh rerun.
- Per-process serialization is not an account-wide or multi-process rate limiter. No provider
  limit or freedom from throttling is guaranteed when provider quotas are unpublished,
  shared, or otherwise outside application control.

## Quote-summary outcomes and selected retry

- Count application-controlled requests and attempts separately by verified listing and
  component; report actual HTTP counts only when the relevant transport is independently
  instrumented. Test a synthetic `TBC` alongside normal and held peers without live calls.
- A confirmed HTTP 404 requires a typed status actually exposed by the supported acquisition
  boundary. It receives no automatic retry for that component. A logged internal error,
  empty profile, unrelated endpoint failure, or fallback success must not be recast as a
  confirmed 404; classify an unobservable cause as ambiguous or a concrete observable error.
  Do not inspect mutable private provider state, parse logs, suppress logs globally, issue
  speculative extra probes, or switch providers. The installed library may retry internally
  before a public getter returns; zero automatic application retries must not be presented as
  proof that the logged quote-summary HTTP 404 itself received no internal retry.
- Do not automatically suppress statement, authorized price, or other-symbol work because
  the quote-summary component failed. Publish independently validated successes alongside
  explicit component failures, subject to 021's confirmed issuer-association rules,
  including the supported developer-confirmed reference path.
- Within the same session and exact current context/generation, an unchanged rerun reuses
  the terminal component outcome, including a failed outcome, without another attempt.
  A deliberate retry or scoped refresh bypasses only the selected outcome and starts a new
  component generation without invalidating unrelated results. Changed request identity,
  catalog revision or applicable price authorization invalidates affected
  reuse. Failure state is not a successful cache entry, durable negative cache, or automatic
  exclusion; feature 019's reviewed quarantine rules remain authoritative.
- Company-evidence work must have a bounded process-local queue and no more than two active
  application-controlled requests, independent of the existing single-download history
  restriction. Demonstrate independently ready work can finish while one request is held. Prove supported
  timeout and concurrent-access behavior for the selected provider before enabling concurrency;
  a future wait timeout or cancelled running future is not evidence that the underlying
  operation stopped. The profile, annual and quarterly company requests have the whole-request
  deadline and local-stop requirements in [021 FR-017](../../021-company-evidence-reset/spec.md);
  this does not change the separate history-download timeout. Do not claim a provider-wide or
  multi-process guarantee.

## Investigating a documented Yahoo access arrangement

The selected next step is research, not automatic endpoint access. Before proposing an
implementation, establish product-specific official documentation for the required profile
and statement data, verified authorization and permitted display/derived-data rights,
availability and cost, structured 404 behavior, timeout/retry controls and request limits.
Generic Yahoo developer terms do not prove any of these for Yahoo Finance. Preserve the single
selected source; no silent dual-source fallback is permitted. Reconcile any proposed interface
change with feature 019's `yf.Ticker` contract and the constitution's free-source rule before
implementation. Do not store credentials in fixtures, source, logs or planning artifacts.
