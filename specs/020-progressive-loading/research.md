# Research: Progressive Loading and Bounded Batches

## Displaying incremental results in Streamlit

**Decision**: Create stable row, cell and detail-section hosts before their respective work.
Use a bounded process-local worker for plain acquisition and a session-owned native Streamlit
polling fragment on the script thread to publish accumulated per-item outcomes, with a
table-level state until catalog identities are known. Poll only while work is pending and
validate intermediate states in an actual browser with a controlled delayed source.

**Rationale**: `src/market_leadership/ui/workflows/discovery_page.py` currently loads discovery
behind a single spinner before rendering the tape, while `_render_member_tape` performs
history, peer-score and verified-window work before building the stock tape. Both detail entry
points acquire history before invoking `render_stock_detail`. AppTest final snapshots do not
establish that a browser saw interim results.

**Alternatives considered**: A single global spinner or blocking the script on slow I/O hides
per-element progress and delays selection events. Worker threads calling Streamlit or mutating
session state risk script-context and stale-selection errors. A separate task-queue service
adds infrastructure without a demonstrated requirement.

## Defining readiness and cohort scores

**Decision**: Track pending, ready, unavailable, empty and failed separately per known display
element; not-requested and stale are distinct presentation conditions. A peer score depending
on the full cohort stays pending until the existing score operation completes.

**Rationale**: An unresolved catalog placeholder is a data-quality state, not evidence that a
load is in progress. Deriving final rankings from an incomplete cohort would change feature
014/019 score semantics.

**Alternatives considered**: Faked numeric defaults or partial scores would appear final and
mislead; blocking all rows on one failed or slow item violates the requested independence.

## Batching and provider limits

**Decision**: Align compatible history batches with the existing feature 019 policy in
[`../019-detail-score-reading/research.md`](../019-detail-score-reading/research.md):
at most five symbols per batch, one concurrent yfinance download per process, explicit
10-second downloader timeout, and configured zero to two retries with 0.5s then 1s retry
delays. These are conservative engineering bounds, not published provider capacity. Honor
`Retry-After` when supplied: wait at least the indicated interval if it is at most 10 seconds;
otherwise stop and expose a retryable failure, never retry early. The 10-second ceiling is a
conservative operational choice, not a provider-limit claim. Keep fallback
single-symbol diagnostics deliberate rather than fanning out automatically.
For a known rate-limit error without inspectable response headers, stop automatic retries;
unavailable headers are not evidence that no instruction was sent. Feature 019 specifies
which publicly exposed metadata is examined and does not claim that yfinance exposes every
response.

**Rationale**: Feature 019 already chose and qualified these exact history limits. Existing
`YFinanceProvider.fetch_daily_history` serializes `yf.download` but passes the entire symbol
set at once; its retry loop currently has no delay. Other endpoints and internal HTTP calls
may differ, so protect all application-controlled remote operations for the affected active
view with explicit bounded concurrency and retry behavior without claiming a count of hidden
requests. Reject invalid retry configurations rather than silently changing them.

**Alternatives considered**: Inventing a documented provider quota or claiming no 429s is
unsupported. Unbounded fanout increases pressure. An arbitrary larger batch conflicts with
the feature 019 policy; silent provider switching violates the constitution.

## Reuse and partial failures

**Decision**: Preserve exact provider/symbols/window/parameters cache identity, existing TTLs,
atomic cache publication, scoped refresh, and feature 019 stale-display restrictions.
Normalize stable batch composition and deduplicate requests. Keep each independently successful
symbol; label ambiguous empty slices as ambiguous rather than confirmed absence or throttling.

**Rationale**: `market_data_cache.py` keys the whole symbol tuple and window, so naive
chunking changes cache identities and may increase calls. Existing failed refreshes preserve
the previous cache generation. A fresh exact-match rerun must make no remote call; do not
invent a per-symbol composable cache or a measurement baseline.

**Alternatives considered**: Persisting partial errors as success prevents recovery; reading
overlapping cache entries as equivalent risks mismatched ranges, identity or freshness.

## Reruns, cancellation and rendering feasibility

**Decision**: Use explicit context identity and generation fencing for state publication.
Cancel queued obsolete batches and discard any completed old-context outcome. Keep Streamlit
UI, cache access and session-state work on the script thread; workers perform only plain
acquisition. Use a single bounded process-local coordinator with session-isolated result
delivery and stop polling after completion. Prove actual in-flight navigation and
first/intermediate rendering in browser tests; adapt the execution design if the browser
cannot meet the contract.

**Rationale**: Streamlit reruns and widget events may be queued while synchronous work runs;
pure unit tests of a generation token cannot prove browser-visible behavior. One process-wide
lock also cannot coordinate independent processes or other clients using the same account.

**Alternatives considered**: Assuming selection changes interrupt synchronous I/O is
unverified; leaving old results on screen under a new selection is misleading.

## Quote-summary 404 and evidence boundaries

**Decision**: Classify a confirmed 404 only when a supported provider boundary supplies a
reliable typed status for the affected component. If the cause is hidden or the response is
empty, retain an explicit ambiguous/unavailable outcome rather than inferring the status.
Do not automatically retry a confirmed 404, parse logs, inspect private mutable provider error
state, perform extra speculative probes, infer delisting, or silently change source. A
component-specific deliberate retry remains possible.

**Rationale**: The installed yfinance is 0.2.66. Its public `Ticker.get_info()` delegates to
the quote info property; the installed quote implementation catches an HTTP error, logs it,
returns `None` for that subrequest and then attempts additional info. Thus the original log
does not, by itself, prove that the public profile result failed, nor does the application
necessarily receive a structured 404. The existing provider classifier already treats an
exception with a direct typed 404 status as non-retryable, but this does not prove that the
observed internal quote-summary status reaches it. Verify any proposed supported status
boundary with an offline test before claiming the logged TBC case is classified. Offline
reproduction also showed that when both internal quote requests fail, `.info` can raise a
generic `TypeError`; when only the quote summary fails, it can return a partial profile
without exposing the status. The installed transport can itself retry an HTTP error with a
different cookie strategy before the public getter returns; application attempt limits
therefore do not prove that an internal 404 received no retry.

**Alternatives considered**: Parsing log messages or relying on private mutable yfinance
globals would couple results to undocumented internals and risk cross-request attribution.
Blanket permanent suppression, treating all empty profiles as delisted, or disabling all
financial statements after one profile error would discard usable data and conflict with the
reviewed-quarantine contract.

### Supported same-source access investigation

The user requested investigation of another supported access approach while retaining Yahoo as
the single source. The installed `Ticker` accepts a custom `curl_cffi` session through its
public constructor, but offline source inspection and controlled reproduction did not find a
public hook that exposes the swallowed quote-summary status or suppresses yfinance's own
HTTP-error cookie-strategy retry. A session-wide `raise_for_status` does not expose the status
through `Ticker.info`, and could alter cookie/crumb error handling. A session timeout setting
alone is not proof of a tighter timeout: installed `YfData.get_raw_json` and `get` pass an
explicit default timeout of 30 seconds to the request, which can override a session default.
The session is therefore a candidate for further verified transport control, not a proven
solution to either requirement.

No separate Yahoo access API with verified suitable access rights, typed status and retry
control was established in this investigation. This is not a claim that none exists. The
[yfinance project](https://github.com/ranaroussi/yfinance) identifies itself as unofficial
and directs users to Yahoo's terms; software licensing does not establish data-use rights.
A new access path would require documented availability and rights, evidence of typed status
and timeout/retry behavior, and reconciliation with feature 019's public `yf.Ticker`
requirement before adoption. Until an acceptable boundary and rights are verified, full
handling of the specific internal 404 and the associated release gate are blocked.

The user selected investigation of a documented Yahoo access arrangement. Yahoo's
[general developer API terms](https://legal.yahoo.com/us/en/yahoo/terms/product-atos/apiforydn/index.html)
refer to API-specific documentation and state that rate limits may apply. The
[Yahoo Terms of Service](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html) impose
restrictions on automated collection and reuse. Neither document on its own demonstrates
that a suitable Yahoo Finance quote-summary and statements API is offered, usable free of
charge, authorized for the deployment, or exposes the required controls. A product-specific
access and rights review is required; do not make automated live requests to discover this.

On the public pages inspected on 2026-11-24, Yahoo's
[developer API catalog](https://developer.yahoo.com/api/) lists Fantasy Sports, not a
Finance quotes/statements API; the old Finance developer URL redirects to the developer
homepage. This establishes only what was found in the inspected public catalog, not that no
other licensed arrangement exists. Yahoo's [business contact page](https://www.yahooinc.com/contact)
offers a Yahoo Finance interest option, but is primarily oriented toward business/advertising
inquiries and does not describe a Finance data API. It requires contact details and consent;
it has not been submitted, and no offer, entitlement or price is known.

**Open evidence gate**: Obtain product-specific official documentation or a response from
Yahoo establishing whether there is an accessible Finance data service, whether the required
profile and statements are covered, cost/free-tier eligibility, request/error and retry/timeout
controls, rate limits, credentials, and rights for caching, display, derived data and the
intended deployment. Validate the applicable terms and the single-free-source constitution
requirement before proposing adoption; do not treat generic API terms as an entitlement.

## Per-component reuse and measurements

**Decision**: Reuse an owning session's unchanged exact-context terminal outcome, including a
separately labeled failure, without starting an identical operation. Keep success cache entries
and failure display state distinct; provide scoped deliberate retry with a component generation
and preserve unrelated results. Measure a synthetic TBC-like scenario and peers before and
after implementation using per-component invocation/attempt counts and elapsed time.

**Rationale**: The current contained-score result is session-cached by cohort, while
`read_fundamentals` acquires profile and three statement components in sequence. The current
`st.cache_data` success paths do not establish that failed component attempts are reused as
safe per-component view outcomes. Controlled measurements are required to establish actual
improvement; application calls are not equivalent to hidden HTTP requests.

**Alternatives considered**: Persisting failure as a successful response hides errors;
automatically introducing a negative-cache or quarantine exclusion changes the reviewed
operator workflow; claiming live-provider timing from synthetic fixtures is unsupported.

## Slow stock and bounded execution

**Decision**: Evolve the existing bounded process-local coordinator with a separate bounded
fundamentals lane of at most two active application-controlled requests; keep yfinance history
downloads serialized. A controlled test must demonstrate that a ready peer completes while one
stock is held, and the UI must publish independent outcomes on the script thread. Prove
supported timeout and concurrency safety before enabling the lane; otherwise the associated
implementation and release gate remain blocked.

**Rationale**: The current coordinator has a single worker, so one blocked acquisition prevents
the next queued acquisition from running. A future timeout or cancellation cannot terminate a
running Python worker. `Ticker.get_info()` and `Ticker.get_financials()` expose no per-call
timeout parameter in the installed version; internal transport defaults alone do not prove a
supported application-controlled timeout across all requested components. Queue and worker
bounds, context fencing and provider-specific safety need separate deterministic validation.

**Alternatives considered**: Unbounded per-stock threads or automatic batch fanout risk
provider pressure and leaks. A single worker meets serialization but cannot demonstrate an
independent peer while a slow request is held. A fake timeout that leaves running workers
accumulating is not a resource bound.
