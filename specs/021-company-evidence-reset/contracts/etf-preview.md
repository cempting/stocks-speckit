# Contract: Temporary Industry ETF Preview

## Inputs and isolation

The developer selects an exact region, classification version and industry and specifies
an ETF candidate. Display both the candidate and the industry's current representation,
including an explicit unmapped state. Preview is session-local and provisional: it does not
write an ETF mapping, create a catalog listing, approve suitability or publish a catalog.
Approval and publication remain governed by [008](../../008-industry-representation-tools/spec.md)
and [010](../../010-manifest-csv-catalogs/spec.md).

Resolve the candidate to an active verified ETF listing in the authoritative catalog and
validate its exact provider symbol, date and current price-source authorization before
price history or cache reuse. Use the existing market-data cache and its authority checks;
an unverified ticker cannot become a price request by entering it in preview. If no eligible
listing exists, identify the candidate, show price and performance as unavailable, and
provide listing-verification guidance. Do not attribute holdings to an unverified ETF.
Do not silently substitute another symbol, listing or provider.

## Results

- Show available latest price and existing representation-performance periods, their source,
  dates and relevant history limitations. Use the existing history and performance semantics;
  missing prices or incomplete periods remain explicit rather than zero-filled.
- Retrieve available selected-provider holdings only for the resolved candidate. Treat
  yfinance's `top_holdings` as returned top holdings, not a complete fund portfolio; the
  adapter must validate symbol, name and weight, expose retrieval time, and report unknown
  as-of date or completeness when not supplied. Ambiguous empty or failed responses are
  failures/indeterminate, not proof the fund has no holdings.
- Compare each resolvable holding with membership in the exact selected industry, scope
  and relevant date. Show the holding, available weight and `match`, `nonmatch`, or
  `unknown`. A nonmatch requires affirmative membership evidence or authoritative complete
  coverage establishing exclusion; unresolved identity, ambiguous date, or insufficient
  coverage is unknown. Show separate holdings and membership completeness limitations.
  Never invent a full-portfolio coverage percentage or an automatic suitability verdict.
- Price, performance and holdings outcomes are independent. Show missing, failed and
  loading states and retry only the failed operation without erasing valid independent
  results. A failed preview leaves the active representation unchanged.

## Caching, concurrency and acceptance

Use explicit one-hour `st.cache_data` freshness for validated remote holdings, keyed by
provider, exact verified listing/symbol, catalog and authority context and request parameters.
Do not cache failures or ambiguous emptiness as success. Price requests use existing cache
keys and authorization; preserve the one-download history limit. Same-session terminal
outcomes, scoped retry and generation fencing follow
[020](../../020-progressive-loading/contracts/acquisition.md); changing industry, candidate,
catalog context or generation prevents an older result from updating the preview.

Deterministic tests cover mapped and unmapped industries, unverified candidates and
verification guidance, unavailable/failed data, partial and unknown coverage, each holding
classification, retry, stale responses, cache and authorization boundaries, and unchanged
representations. Real-browser tests at 1440px and 390px exercise the preview and its
limitations without clipping, page-wide horizontal scroll or hover-only actions.
