# Stock and ETF Fetching Contract

**Authority**: [Feature 019 spec](../spec.md), FR-019 through FR-025. Existing identity,
permissions, chart, screening and peer-score contracts remain authoritative. The
[reference note](../../../docs/references/yfinance/yfinance_bulk_loading_spec.md) is not an
approved implementation contract and contains interfaces not present in the pinned version.

## Scope and provider

- Fetch price history only for stocks and ETFs required by an existing active view. The existing
  Discovery peer cohort may load the fundamentals it requires for verified, authorized members
  and uses. Additional financial acquisition for the company-score detail is limited to the
  open verified stock. Check permissions for each intended use before affected acquisition,
  cache reuse and scoring; do not retain a peer score when its required underlying use is
  denied or revoked. A CAP-display denial alone does not block an independently permitted
  peer score. Do not add a CAP fetch, ETF metadata, company-score batches, extra catalogs,
  an insider transaction ledger, or a second source.
- Apply this contract when yfinance is the selected source. Do not override an existing explicit
  provider selection or silently change the behavior of another configured provider.
- Preserve listing and issuer verification, source assessment, provider permissions, current
  chart ranges, adjusted OHLCV semantics, split evidence, and Discovery list scoring.
- No remote call happens for an unverified or unauthorized identity. Provider rights for display
  and derived use remain a hosted-publication gate.

## Price request and outcome

- Use the supported public `yf.download` interface. Preserve daily interval, explicit
  `auto_adjust=True`, `actions=True`, ticker grouping, and conversion of inclusive application
  end dates to the exclusive provider end date. Handle both flat and MultiIndex frames,
  including a single symbol; preserve gaps and per-symbol calendar alignment.
- Coalesce duplicate active-view requests and bound batch size, concurrency, retries and delay.
  Choose limits from reproducible measurements and provider guidance; never assert that the
  reference note's illustrative numbers are provider quotas. Do not use global debug switches or
  mutable yfinance private error dictionaries. Concurrent requests must not cross-contaminate
  symbols or results; validate the pinned version's shared-state behavior before selecting a
  concurrency strategy.
- Expose a distinct result for every requested symbol. Empty, malformed, missing, rate-limited,
  and timed-out responses are explicit; distinguish a known exception from an unknown empty
  response. Preserve other symbols' validated data. Do not cache ambiguous emptiness as success.
- A deliberately requested single-symbol diagnostic and a reviewed temporary request-scoped
  exclusion are governed by [the stock-list and quarantine contract](stock-list-quarantine.md).
  They do not change provider selection or permit permanent inactivity to be inferred from an
  error message. A diagnostic is bounded independently of ordinary retry.

## Company evidence and temporal validity

- Use the supported single `yf.Ticker` profile and quarterly statement interfaces. Read usable
  facts from responses already acquired first; any extra ownership or other request is bounded,
  cached and limited to the active stock. `yf.Tickers.get_info` is not available in 0.2.66.
- Map current assets, interest expense and relevant financial rows, cash-flow signs, valuation,
  dividend and insider percentage when actually present. Record identity, unit, source, fiscal
  period and appropriate observation or retrieval time. Derive only with consistent currency,
  basis, units and valid denominators; preserve reported zeros and non-meaningful values.
- Apply the score contract's ROE, otherwise ROIC, not ROCE as a substitute. Formulas must define
  quarterly versus trailing inputs and cash-flow signs. Missing or uncertain inputs remain
  excluded. No given ticker is guaranteed complete statement history or all fields.
- Eligible source-provided current multiples may be used in the current score and must be
  labeled "retrieved-current" with their retrieval time; disclose an unknown observation date.
  Their fetch date or a nearby price date alone is not a verified observation date. Historical
  score points require proven availability by the point's cutoff and any applicable dated
  valuation; otherwise omit the component. Do not backfill a past quarter with a current
  value or revised fact.

### Normalization and derivation rules

Use the score contract's percent-point units for scored percentages; normalize a provider ratio
only when its field definition establishes its scale. Store raw financial values in their source
units and retain the derivation and source identifiers. Avoid assuming that a missing row is zero.

| Component | Eligible input or derivation |
|---|---|
| Margins | Same-period gross profit, operating income, net income or free cash flow divided by positive, comparable revenue. FCF is reported FCF or operating cash flow minus the absolute capex outflow. |
| Return on capital | Reported ROE, otherwise reported ROIC, when definition and scale are known; or TTM net income divided by the positive average of comparable opening and closing equity for ROE. Do not substitute ROCE. |
| Growth and EPS consistency | Compare matching fiscal quarters only; growth requires a valid positive earlier denominator. EPS consistency uses at least four actual comparable year-over-year pairs and its own specified comparison rule. |
| Current ratio and debt/equity | Same-period current assets/current liabilities, or total debt/equity, respectively; denominator must be positive. |
| Interest cover | Same-basis EBIT divided by positive interest expense magnitude; do not mix a quarter with a trailing year or interpret a missing expense as zero. |
| Current valuation | Use a source-provided current multiple with its definition and retrieval-time limitation, or derive from a dated, currency-compatible market input and matching TTM financial inputs. P/E additionally requires positive earnings. |
| FCF yield | TTM FCF divided by a positive, currency-compatible dated market capitalization; exclude if dates, basis or currencies are not established. |
| Ownership | A sourced insider-ownership percentage with known scale and documented freshness; unknown source date is labeled as such. It is not inferred from transactions. |
| Dividend yield and payout | Use a defined current source ratio, or derive compatible trailing per-share dividends over a valid corresponding price or positive earnings. Preserve the non-payer exclusion. |

Available data does not establish historical availability by itself. A future implementation
must preserve filing/vintage evidence where supplied and omit a historical component when it
cannot do so; do not assume source fields or periods are available for every issuer.

## Cache, failure and retry

- Cache reusable successful data with `st.cache_data` keyed by provider, normalized symbols,
  date window, relevant request parameters, schema and applicable evidence authorization.
  Cache no credentials or user-specific selections. Keep the existing one-hour fresh lifetime
  unless supported by evidence and a documented change.
- A validated fresh per-symbol success can serve overlapping batches only when the selected
  provider, verified listing, authoritative symbol, mapping revision, inclusive window, all
  relevant parameters, schema and current permissions match. Preserve its original retrieval
  timestamp. Do not reuse failures, ambiguous emptiness or quarantine exclusions as successes.
  Targeted refresh invalidates or bypasses only the selected per-symbol request; other
  successes remain reusable.
- Callers carry the verified listing, reviewed mapping revision and current applicable
  permission context through the request and provider/cache boundaries. Check current
  authorization before cache reuse and before remote acquisition; missing, invalid or denied
  context fails explicitly without a cache success or remote request. The context must not put
  credentials or session-specific selections in cached response values.
- Before price reuse or acquisition, resolve the current authoritative reviewed catalog from
  the configured catalog entry through the existing integrity-checking catalog reader. Verify
  that its revision equals the request's mapping revision and that its verified listing record
  matches the requested listing ID and authoritative provider symbol. Perform this check
  outside any cache whose hit would bypass it. A missing, unreadable or invalid catalog,
  mismatched binding or superseded revision fails explicitly before a cache hit or source
  request, including forced refresh, selected retry, diagnostic and stale-price display.
  Do not silently substitute a new listing or revision into an old request. A new catalog
  revision makes all old-revision price entries ineligible even when a mapping is unchanged.
  A newly constructed, authorized request using the current catalog may acquire fresh data.
- Preserve or resolve the verified listing identity for active-view ETF representations,
  benchmarks and every reviewed basket constituent before constructing their price requests.
  Do not reduce the request to symbols alone or change the reviewed basket's composition.
- Obtain current price permission from the existing reviewed source-assessment system. Require
  explicit approval for the selected source's price data and each intended use: collection,
  normalized retention, display and derived use, as applicable. Approval for company financial
  facts alone is insufficient. Recheck the relevant approved, unexpired and unrevoked
  assessment before cache reuse, acquisition and other affected uses. Missing, invalid or
  denied approval fails the affected use explicitly; synthetic test approvals are not provider
  rights evidence.
- A trusted deployment owner records, updates and revokes reviewed price permissions through
  the local source-assessment administrative command, independently of quarantine enablement.
  Require review evidence, protect the command and store using deployment-owner-controlled
  access, and reject conflicting updates explicitly. Never automatically grant permission
  or treat a synthetic test assessment as actual rights evidence.
- A targeted refresh forces the relevant source request without clearing unrelated entries.
  Retain a prior validated success separately from refresh failures for up to 24 hours after
  actual retrieval. On failed refresh, present it only for the identical, still-permitted request,
  prominently labeled stale with retrieval time and the failure reason; no stale success-shaped
  response, silent ranking/screening/score reuse, or unauthorized cross-identity reuse.
- Do not cache failures or ambiguous emptiness as successes. Limit automatic retry attempts;
  after exhaustion show an actionable error and permit an explicit retry. Keep successful
  items usable when another fails. Inject the clock and request functions for deterministic
  tests; ordinary widget reruns do not re-fetch fresh data.
- For a classified retryable failure, interpret `Retry-After` as non-negative finite delay
  seconds or an HTTP-date. Calculate a date's remaining wait from current UTC time, treating
  a past date as zero. Honor waits up to 10 seconds using the longer of that wait and the
  default 0.5/1-second retry delay; do not retry automatically above 10 seconds. If the
  instruction is unreadable, stop automatic retries and expose the failure. Use the default
  delay when inspectable headers confirm the instruction is absent. For a known rate-limit
  failure with no visible instruction and unavailable header metadata, stop automatic retries,
  expose the failure and permit deliberate retry; do not infer that the provider sent no
  instruction. If no instruction is visible and one exposed mapping is inspectable and empty
  while another exposed mapping is inaccessible, stop automatic retries and expose the failure
  with deliberate retry available, including for non-rate-limit failures. Other classified
  retryable failures with no inspectable header mapping use the default delay.
  If a valid instruction is visible but another exposed mapping is inaccessible, stop
  automatic retries for a known rate limit. For another classified retryable failure, honor
  the visible instruction subject to the existing wait and retry limits. Expose a stopped
  failure and permit deliberate retry.
- Inspect only publicly exposed error metadata: both the exception's and its public response's
  header mappings when present, and status exposed directly or by that response. Header names
  are case-insensitive. Honor an instruction visible in either mapping even if the other mapping
  is empty. If both contain instructions, parse them against the same current UTC time; different
  waits stop automatic retries and expose the failure, while equivalent waits follow the ordinary
  bounded policy. An unreadable instruction stops automatic retries. An empty exception mapping
  does not confirm absence when an attached response's headers are inaccessible. An empty
  inspectable mapping is distinct from missing or inaccessible headers. Classify an actually
  surfaced public yfinance rate-limit exception as a known
  rate-limit failure without inventing headers; a swallowed error or empty frame remains
  ambiguous. Do not read private globals, parse logs or claim that `yf.download` exposes
  every response. Test direct and response-attached headers, confirmed absence, unavailable
  metadata, both header value forms and malformed values with injected errors and clock.
  These tests do not establish that yfinance exposes live response headers.
- The retry budget is the configured count of retries, not an additional total waiting-time
  limit.
- Carry an explicit selected-failure retry intent from the user action through the request,
  cache and provider boundaries; distinguish it from ordinary refresh and the independently
  bounded diagnostic. For yfinance, partition only selected failed symbols into one-symbol
  downloader calls, each with the T047 timeout, classified-error retry limit and delays. Do not
  satisfy the selected retry from cache instead of attempting acquisition, automatically fan
  out exhausted batches, invalidate unrelated successes or bypass identity and permission
  checks. One logical quarantine retry may include those bounded provider attempts while
  bypassing only the selected exclusion for that logical request.

## Acceptance measurement

Use the same deterministic five-symbol mixed stock/ETF sequence before and after the change,
including an unchanged rerun and a return to a previously selected view. Report comparable
provider invocations and elapsed time. The amended sequence must make fewer provider invocations
than baseline and zero additional remote calls on the unchanged fresh rerun.
For the recorded T025 A, unchanged A, subset B, A-return sequence, the expected total is exactly
one provider invocation, with all five symbols acquired by A and B served from matching
per-symbol successes. Enrich the post-change fixture with reviewed synthetic listing, mapping and
permission context without changing the original symbols, dates, view sequence or recorded
baseline. The original baseline did not contain that context; state this difference when
comparing counts and do not claim a historical identity-aware measurement.

Separately capture a reproducible five-symbol baseline and comparison through actual stock and
ETF view workflows and their actual cache layers, including an unchanged rerun and A-to-B-to-A
navigation. Explicitly record when a workflow has no Streamlit price cache; do not add one to
manufacture the baseline. This does not waive the final caching requirement.
Identify the baseline revision and any existing amendment changes. Count workflow/cache calls,
provider invocations and mocked downloader calls separately; mocked downloader calls are not
measured HTTP requests. If a truly pre-change workflow baseline cannot be verified, label the
available baseline accurately and report the gap rather than inventing one. Separately test one
failing symbol, one ambiguous empty response, retry exhaustion, targeted refresh, and stale
eligibility at and beyond the 24-hour boundary.
