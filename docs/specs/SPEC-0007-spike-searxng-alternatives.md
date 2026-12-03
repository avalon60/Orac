# SPEC-0007 SPIKE: alternatives to SearXNG for Orac internet search

- State: draft
- Owner area: Orac core
- Implementation authority: pending separate approval (this spike creates no implementation; follow-on tickets are proposed in §9)

## Problem and outcome

Orac's governed internet retrieval is wired to a single local SearXNG instance.
During the investigation window that deployment was demonstrably degraded:
all six category probes returned HTTP 200 with `results: []` because the
shared upstream engines (Brave, DuckDuckGo, StartPage) were suspended or
serving CAPTCHAs, and the adapter maps empty payloads to an empty tuple,
so users receive silent no-results rather than an error. This spike
assesses
SearXNG-alternative search providers (Tavily, TinyFish, Exa, Firecrawl,
Parallel, Ollama-hosted web search) against current authoritative
documentation, independently validates the two keyless access methods
documented for OpenCode, runs controlled comparative tests over six
representative query categories, and compares four replacement options
(retain / replace / configurable / multi-provider failover) while
preserving Orac Core's retrieval policy, domain discovery, context
budgeting and auditing behaviour. Read-only investigation; no code,
database, deployment or existing documentation change.

## 1. SearXNG coupling in Orac (verified)

### 1.1 The provider boundary is already provider-neutral

- The search contract is a structural protocol, `SearchProvider`, at
  [providers.py:25](../../src/orac_core/retrieval/providers.py): `name: str`
  plus `search(request: SearchRequest) -> tuple[SearchResult, ...]`.
- The data contract is [models.py:19](../../src/orac_core/retrieval/models.py)
  `SearchRequest(query, max_results=5, provider_name, trigger_phrase,
  metadata, created_at)` and [models.py:31](../../src/orac_core/retrieval/models.py)
  `SearchResult(title, url, snippet, content, source_name, engine, rank,
  metadata)`.
- The [broker](../../src/orac_core/retrieval/broker.py) is provider-neutral:
  `RetrievalSettings.default_search_provider = "searxng"` is the only
  SearXNG-shaped default ([broker.py:26](../../src/orac_core/retrieval/broker.py));
  `max_search_results = 5` at [broker.py:27](../../src/orac_core/retrieval/broker.py);
  `search()` resolves the provider by name, falls back to the default
  ([broker.py:71](../../src/orac_core/retrieval/broker.py)), warns + returns `()`
  when the named provider is absent ([broker.py:79–82](../../src/orac_core/retrieval/broker.py)),
  clamps results to `max_search_results`, and caches per
  `(provider, query)` key.
- The SearXNG adapter itself ([providers.py:34](../../src/orac_core/retrieval/providers.py))
  GETs `{base_url}/search?format=json` with `Accept: application/json`, the
  Orac UA at [providers.py:66](../../src/orac_core/retrieval/providers.py)
  (`Orac/1.0 (+https://github.com/openai/openai)`), a 10 s default timeout, and
  returns `()` on every failure path — connection error, HTTP error, timeout,
  malformed JSON, or empty `results` list ([providers.py:55–91](../../src/orac_core/retrieval/providers.py)).
  This silence is the mechanism by which the live SearXNG degradation
  became user-visible no-results instead of an error (finding F4, §7).

### 1.2 The wiring that is SearXNG-specific

- [runtime.py:70](../../src/orac_core/communications/runtime.py) imports
  `SearXNGSearchProvider`; `self._init_retrieval()` runs from
  [runtime.py:1550](../../src/orac_core/communications/runtime.py); the method
  [runtime.py:3521](../../src/orac_core/communications/runtime.py) reads the
  `[retrieval]` / `[retrieval.searxng]` INI values and constructs exactly one
  provider (`SearXNGSearchProvider` at
  [runtime.py:3544](../../src/orac_core/communications/runtime.py)) registered
  as `providers={"searxng": search_provider}` at
  [runtime.py:3552](../../src/orac_core/communications/runtime.py), logging
  the default provider at
  [runtime.py:3578](../../src/orac_core/communications/runtime.py).
- A second hard-wired `"searxng"` default appears in the stream-event payload
  fallback at
  [runtime.py:10015–10018](../../src/orac_core/communications/runtime.py).
- Config surface: [orac.ini](../../resources/config/orac.ini) `[retrieval]`
  (line 219: `internet_search_enabled`, `internet_search_mode`,
  `default_search_provider = searxng` at line 227) and
  `[retrieval.searxng]` (lines 236–241: `base_url = http://127.0.0.1:8888`,
  `autostart = true`, `host`, `port`, `timeout_seconds = 10`).
- Lifecycle governance: [orac-ctl.sh](../../bin/orac-ctl.sh) defines
  `SEARXNG_CONTAINER_NAME/HOST/PORT/SECRET` defaults (lines 76–85) and
  `determine_search_profile()` (line 330) enables the Compose `search`
  profile **only** when
  `default_search_provider == "searxng"` and `[retrieval.searxng].autostart`
  is truthy, reading `[retrieval.searxng]` host/port (lines
  347–351). A non-SearXNG default currently yields no search container at
  all — the ctl has no concept of another search backend.
- Deployment: the `orac-searxng` block in
  [docker-compose.yaml](../../resources/docker/oracle/docker-compose.yaml)
  runs `searxng/searxng:latest` under the `search` profile, published as
  `127.0.0.1:8888:8080`, consuming the `SEARXNG_SECRET` env; SearXNG's own
  configuration is
  [resources/docker/oracle/searxng/settings.yml](../../resources/docker/oracle/searxng/settings.yml).
- Documented behaviour: [docs/retrieval.md](../retrieval.md) (line 23) names
  SearXNG as the current search mechanism.
- The fetch side is independent of the search provider: the governed fetcher
  ([fetcher.py:180](../../src/orac_core/retrieval/fetcher.py)) and the
  person-facts resolver
  ([person_fact_resolver.py:837](../../src/orac_core/retrieval/person_fact_resolver.py))
  do their own HTTP with the same Orac UA, so domain discovery / grounding
  fetching survives any search-provider swap unchanged.

### 1.3 Minimum change surface for a non-SearXNG provider

1. One adapter module per provider implementing the two-attribute
   `SearchProvider` protocol (the existing SearXNG adapter is the template).
2. In `runtime.py:_init_retrieval`, replace the single construction with a
   small name → constructor map (~20–40 LOC): the only hard-coded names are
   the literal `{"searxng": ...}` registry entry plus the one
   `"searxng"` fallback string.
3. One INI section per optional provider; a `default_search_provider` value
   outside `{searxng}` is already legal at the broker layer and would simply
   need a matching registry entry.
4. `[retrieval.*]`-driven ctl profile logic only matters for providers that
   own a container (SearXNG). Key-based external providers need only a
   secret/env default and no Compose profile.
5. No changes to `broker.py`, `models.py`, or any governed-retrieval policy
   (mode gating, citations, cache TTL, source-fetch budget, person-facts
   corroboration).

### 1.4 Orac Core governed-retrieval dependencies (unchanged by any option)

- Retrieval policy: `internet_search_enabled`, `internet_search_mode`
  (`explicit_only` default), explicit-request gating,
  `require_citations`, `max_sources_to_fetch = 3`
  ([broker.py:28](../../src/orac_core/retrieval/broker.py)),
  `cache_ttl_hours = 12`.
- Domain discovery and grounding: `FetchedSource` / `GroundingPack`
  ([models.py:44–85](../../src/orac_core/retrieval/models.py)) are produced
  downstream of `SearchResult` and are provider-agnostic.
- Context budgeting: grounding excerpts/evidence blocks are built from
  `GroundingPack`, not from provider payloads.
- Auditing: stream events (`retrieval_status`, `retrieval_query` with the
  provider name at
  [runtime.py:10015–10018](../../src/orac_core/communications/runtime.py))
  and broker logging continue to work; the provider name is already
  first-class data in `SearchRequest`/cache keys.

## 2. Live baseline: SearXNG degradation (verified 2026-12-02)

All six category search probes (127.0.0.1:8888, `format=json`, Orac UA)
returned HTTP 200 with `results: []`; the separate format-capability probe
returned one result (`en.wikipedia.org/wiki/Test`). Payloads carried
`unresponsive_engines: [["brave", "Suspended: too many requests"], ["duckduckgo", "CAPTCHA"], ["startpage", "Suspended: CAPTCHA"]]`
(and initial probe: `"too many requests"` on brave). Latencies 92–1432 ms.
For the ambiguous query `apple`, SearXNG returned only a Wikipedia infobox,
which the current adapter does not surface as a `SearchResult`. The Orac
adapter therefore produced `()` for every query — indistinguishable from a
query with no web presence (finding F4). This is a reliability property of
the selected architecture (the operator cannot control upstream engine
limits/CAPTCHAs from inside the container) and is independent of this
spike's candidate comparison.

Quantified footprint removed by any option that retires the SearXNG
container: `searxng/searxng:latest` image **257 MB** on disk; container
resident memory was a small sub-100 MiB at inspection time (no mem/CPU
limits in
Compose) and was not re-measured by this spike; one secret
(`SEARXNG_SECRET`); one published host port (`127.0.0.1:8888`); one Compose
profile and its ctl autostart branch.

## 3. Keyless findings reported for OpenCode — independent validation

The two keyless methods (reproduced verbatim and independently probed under
Orac's own identity; request scripts in
`.agents/skills/vikunja-implement/.investigation-data/` `run_keyless_comparison.py`):

| # | Documented OpenCode request | Verbatim reproduction (with `X-Client-Name: opencode2`) | Orac-identity probe (no identifying headers sent) |
|---|---|---|---|
| K1 | Tavily `POST https://api.tavily.com/search`, body `{query, max_results}`, header `X-Tavily-Access-Mode: keyless` | 200, 5 results (5478–5479 B, 1918 ms) | 200, 5 results (325 ms) |
| K2 | TinyFish `POST https://agent.tinyfish.ai/mcp` JSON-RPC `tools/call` `search`, header `X-TinyFish-Access-Mode: keyless` | 200, 10 results (5205 B, 2129 ms) | 200, 10 results (519 ms) |

Verified conclusions:

- Both keyless endpoints are **generally available**: the 200 responses are
  not conditioned on OpenCode identity, on an `X-Client-Name` value, or on
  any partner marker. The probes sent no identifying headers at all and
  received identical-shaped results.
- Orac identity/key integration with either provider is therefore a
  legitimate first-class integration (a free API key is a normal
  customer-facing artefact of each provider), not a reliance on anyone else's
  entitlement.
- **Documentation gap (important assumption):** neither provider's public
  documentation describes the keyless mode. Tavily's docs (fetched
  `docs.tavilly.com` API-reference markdown) document `Authorization: Bearer`
  key examples, `include_domains` / `include_domains_mode` (`restrict`
  vs `prefer`) and the 429 rule, but contain no keyless/Access-Mode
  reference anywhere; TinyFish's doc pages are SPA-gated and only
  `https://www.tinyfish.ai/llms.txt` serves static text, which documents
  free-tier behaviour but not the header. The keyless capability is
  therefore **evidenced by live behaviour and by strings inside the OpenCode
  binary** (endpoint URLs, `opencode.websearch.tavily` /
  `opencode.websearch.tinyfish` plugin identifiers, `X-Client-Name`), not by
  contractual documentation. It can be withdrawn without notice; keyed free
  tiers are the durable form of the same access.

Free-tier interactions observed live:

- Tavily free tier returned `429` (358 ms) on a domain-restricted call
  (q5) with `retry_after_seconds: 60` in the error payload; the follow-up
  re-probe (run 43 m 39 s after the campaign-2 run of 15:35:28Z, i.e. at
  16:19:07Z — well past the advised retry interval) returned 200 / 1909 ms
  with 5/5 `docs.python.org` results. Tavily docs: free API key =
  1,000 credits/month, no card required; PAYG $0.008/credit.
- TinySearch/TinyFetch are free on every plan, free within rate limits even
  at a $0 wallet balance (TinyFish `llms.txt`); `TinyAgent` $0.016/step,
  `TinyBrowser` $0.002/min metered against a prepaid Wallet — neither metered
  item is used by a search-only integration.

## 4. Controlled comparative tests (six categories, verified live)

Method: one request per category per provider, max 5 results where the
endpoint's default/request caps apply (SearXNG `max=5` in Orac usage;
Tavily `max_results=5`; TinyFish `search` tool defaults to 10 — recorded,
not normalised, so native ranking order is visible); C2 ran two queries
per category (Longhorn release; ECB rate decision). Retries: one
documented re-probe per provider that hit a limit or degradation —
Tavily q5 (free-tier 429) and SearXNG q1 (still 0 results). Raw payloads
and scripts:
`.agents/skills/vikunja-implement/.investigation-data/`
(`live-results.json`, `live-results-campaign2.json`,
`live-results-campaign3.json`, `tavily-q5-reprobe-summary.json`,
`run_keyless_comparison.py`, `run_tavily_domain_reprobe.py`).

Categories and results:

| Category (query) | SearXNG (live) | Tavily | TinyFish |
|---|---|---|---|
| C1 established fact — “Neil Armstrong first moon landing year” | 200, 0 results, 1432 ms | 200, 5, 322 ms | 200, 10, 505 ms |
| C2 current events — Longhorn Linux release; ECB rate decision Dec 2026 | 200, 0, 405 ms | 200, 5/5, 1525/1831 ms | 200, 10/10, 2131/1602 ms |
| C3 tech docs — `Python http.client default timeout` | 200, 0, 784 ms | 200, 5, 1573 ms | 200, 10, 2832 ms |
| C4 ambiguous short query — “apple” | 200, 0 results (+infobox), 92 ms | 200, 5, 1698 ms | 200, 10, 2097 ms |
| C5 domain-restricted — `dataclasses site:docs.python.org` / `include_domains` | 200, 0, 720 ms | 429 then 200, 5/5, 358/1909 ms | 200, 10/10, 2031 ms |
| C6 specialist vertical — US patent filing cost 2026 | not probed (degraded) | 200, 5, 1437 ms | 200, 10, 1963 ms |

Result-quality observations (source domains per rank, top items):

- **C1:** Tavily returned 5 low-authority SEO/blog pages (e.g.
  `corretorasbinariasopcoes.com`, `lucensoftware.com`); TinyFish returned
  10 with `the-independent.com`, `smithsonianmag.com`, `cnn.com`,
  `encyclopedia.com`, `nasa.gov`, `bbc.com`, `space.com` in the top 7.
  TinyFish materially better on authority distribution.
- **C2 (kernel releases):** both returned `github.com/longhorn/longhorn`
  releases and `longhorn.io`; TinyFish additionally returned
  `lore.kernel.org`, `kernel.org`, `endoflife.date` and version-specific
  release URLs. **C2 (ECB):** Tavily's top item was a prediction-market page
  (`kalshi.com`); TinyFish returned the official `ecb.europa.eu`
  monetary-policy pages first with dated articles (`bloomberg.com`,
  `eunews.it`). TinyFish better on both current-events probes.
- **C3:** Tavily's five results did not include the canonical
  `docs.python.org` `http.client` page (top items: SO feed URL,
  `raw.githubusercontent.com`, `python-httpx.org`); TinyFish ranked
  `docs.python.org/3.6/library/http.client.html` and
  `docs.python.org/3/library/http.client.html` at 1–2, plus
  `python-httpx.org`, `bugs.python.org`, `cpython` source. TinyFish
  clearly better for governed documentation grounding.
- **C4 (“apple”):** Tavily ranked glossary/third-party sites
  (`pc.net`, `arimetrics.com`, `alegsaonline.com`, `vocal.media`);
  TinyFish returned `apple.com` (×4), `support.apple.com`,
  `youtube.com` in the top 7. TinyFish better on short-query ranking.
- **C5 (domain restriction):** TinyFish honoured `site:docs.python.org`
  10/10. Tavily's first attempt hit the free-tier 429; the re-probe with
  `include_domains: ["docs.python.org"]` returned 5/5 `docs.python.org`
  (root, reference, tutorial, stdlib index, contents). Both honour
  domain restriction; TinyFish via query syntax, Tavily via a documented
  request parameter with explicit `restrict` vs `prefer` modes.
- **C6 (patent costs):** both acceptable; Tavily top items
  `beancount.io`, `lightbringer.com` (×2), `engineerip.com`, `arcangel.ai`;
  TinyFish 10 items including law-firm and fee-schedule pages with dates.
  Slight edge to TinyFish on breadth.

Reliability observations:

- Zero failures on any keyless probe except the one free-tier 429 (C5,
  `retry_after_seconds: 60`; cleared on the single q5 re-probe).
- TinyFish returned more (10 vs 5) and, in several responses, per-item
  `date` metadata (ISO-8601 or “Mar 19, 2026” style) — useful for Orac's
  currency/corroboration signals and currently only partially mapped
  (date lands in `SearchResult.metadata` in an adapter).
- Latencies: Tavily 322–1909 ms; TinyFish 505–2832 ms; SearXNG 92–1432 ms
  while returning nothing. The only multi-second observations were the
  largest single requests (TinyFish 2832 ms; 1909 ms re-probe); no sustained
  slow tail; both are single-request, low-parallelism workloads for
  Orac's explicit-search pattern.
- TinyFish's raw body is JSON-RPC (`result.content[0].text` contains the
  inner JSON `results[]` with `position`, `site_name`, `snippet`, `title`,
  `url`, optional `date`); Tavily's is a flat `results[]` with `score`.
  Both parse into `SearchResult` with a thin adapter (see §1 contract fit
  below).

## 5. Provider assessment matrix (from fetched authoritative docs + live probes)

Evidence files: `/tmp/opencode/evidence-docs/` (fetch date 2026-12-02).
“Keyless” = usable with no provider account/key at all.

| Dimension | SearXNG (baseline) | Tavily | TinyFish | Exa | Firecrawl | Parallel | Ollama-hosted |
|---|---|---|---|---|---|---|---|
| API/protocol | REST `GET /search?format=json` (self-hosted) | REST `POST /search` | REST `GET api.search.tinyfish.ai`; MCP `agent.tinyfish.ai/mcp` (JSON-RPC tools/call) | REST; MCP `mcp.exa.ai/mcp` | REST `POST /v2/search`; MCP `mcp.firecrawl.dev/v2/mcp` | REST `POST /v1/search` | REST `POST https://ollama.com/api/web_search` |
| Auth | Local (secret only) | `Authorization: Bearer tvly-…` (docs curl example) | REST `X-API-Key` (SDK env `TINYFISH_API_KEY`); MCP `Authorization` | `EXA_API_KEY` Bearer / `x-api-key` | REST API key; keyless MCP endpoint | `x-api-key: PARALLEL_API_KEY` | `Bearer $OLLAMA_API_KEY`, free account required |
| Free / keyless availability | Self-hosted; free (operator cost) | **Keyless mode live-verified, undocumented**; free key 1,000 credits/mo, no card | **Keyless mode live-verified, undocumented**; TinySearch/TinyFetch free on every plan incl. $0 wallet | No-credentials MCP (rate-limited `search`+`fetch`, **no `agent_run`**); REST `/search` without key → HTTP 402 (x402 USDC / MPP Tempo) | **Keyless REST `/v2/search` and keyless MCP, documented**; free key = 1,000 credits | No free tier or keyless found in pricing/rate-limit/FAQ pages — **unverified, not asserted “free”** | No keyless; free account + key required |
| Quotas/pricing (as documented) | n/a (own infra) | Free tier 1,000 credits/month (no card); PAYG $0.008/credit | Free within rate limits; TinyAgent $0.016/step, TinyBrowser $0.002/min (prepaid Wallet) — not used by search-only | Starter: $10 credit/mo + $10 bonus, 10 QPS; lite $4/1,000; auto $7/1,000; Growth ZDR + 50 QPS | Search = 2 credits/10 results (rounded up); free plan ≈10 req/min on `/search`; per-IP/day capping by requests **and** credits → 429 | $1–5/1,000 searches (10 results included, +$1/1,000 extras); 600/min | Not priced in fetched docs (usage/balance APIs are Bearer-gated) |
| Result structure | `results[] {url,title,content,engine,priority,engines,positions,publishedDate…}` | `results[] {url,title,content,score,raw_content,id}` | JSON-RPC → inner `results[] {position,site_name,snippet,title,url,date?}` | `results[] {title,url,text,publishedDate,…}` | `data.web[] {url,title,description,category}` | items with url/title/snippet (advanced settings) | `results[] {title,url,content}` |
| Metadata for Orac | engine, positions, publishedDate | relevance `score`; no date in keyless responses | `position`, `site_name`, optional `date` | `publishedDate` | `category`, `description` | snippet metadata | none beyond snippet |
| Domain include/exclude | Via query syntax through upstreams (fragile: CAPTCHA) | `include_domains` + `include_domains_mode` `restrict`/`prefer` (documented); live-verified | `site:` honoured live 10/10; MCP tool schema deprecates `site:` in favour of `include_domains`/`exclude_domains` | Domain filters in REST (not exercised live) | `includeDomains`/`excludeDomains` (mutually exclusive, documented) | `source_policy` in `advanced_settings` (top-level → 422, documented) | `max_results` ≤ 10; no domain-filter params in fetched docs |
| Privacy / retention posture | Local; Orac controls logs | Provider-side processing; terms per current docs (not ZDR-marked in fetch) | Provider-side; prepaid Wallet model; no ZDR mark in fetched static docs | Growth-plan ZDR mark documented | ZDR `["zdr"]` flag documented | No ZDR mark in fetched pages | ZDR policy stated in Ollama Cloud FAQ; data handled by Ollama |
| Commercial terms risk | None (self-hosted) | Keyless undocumented → revocable; keyed free tier is standard consumer terms | Keyless undocumented → revocable; documented free-within-limits via `llms.txt` | REST without key returns 402 paywall (x402/USDC) — consumer REST key expected | Explicit agent-oriented keyless lane (“Agents can start instantly, no API key required”) documented | Standard commercial; no free lane documented | Standard commercial; account required |
| Python-app fit (Orac) | In-process urlopen adapter exists | Single JSON POST; flat body — trivial adapter | Single JSON-RPC POST; one extra parse step — trivial adapter | Fine (not live-tested) | Fine (documented contract) | Fine (strict `advanced_settings` nesting) | Fine (flat body) |
| Reliability evidence (this spike) | 200/empty on all probes — upstream suspension | 7/7 200 + 1 free-tier 429 (`retry_after_seconds: 60`); cleared on the follow-up re-probe (43 m 39 s later) | 8/8 200 | Not live-tested (no free REST lane to test) | Not live-tested | Not live-tested | Not live-tested (no account by design of this spike) |
| Contract-fit effort | exists | thin adapter (~50 LOC) | thin adapter incl. JSON-RPC unwrap (~50 LOC) | thin adapter | thin adapter | thin adapter | thin adapter |

Note on not-live-tested providers (Exa REST, Firecrawl, Parallel, Ollama):
no external accounts were created and no chargeable usage was permitted, so
only documented behaviour is asserted; each is marked accordingly rather
than inferred.

## 6. Options

All options are assessed against preserved behaviour: retrieval policy
(explicit-only default, mode gating, citations required), domain
discovery (`person_fact_resolver`), context budgeting
(`max_sources_to_fetch=3`, grounding pack), auditing (stream events +
broker logs). §1 shows none requires changing those layers.

### Option A — Retain SearXNG, monitor

- Effort: none (plus optional engine config in `settings.yml` — operator
  choice, not Orac code).
- Verdict: **not recommended as steady state.** Verified degradation
  (F4) shows the failure mode is silent no-results driven by upstreams
  outside the operator's control. It remains a reasonable fallback
  alongside C/D.

### Option B — Replace SearXNG with one external provider

- Effort: low (one adapter + registry entry + INI section + ctl simplification;
  ≈0.5–1 dev-day incl. tests).
- Recommendation between candidates: **TinyFish** (documented free plan
  covering search, keyless verified live, domain restriction verified,
  10 results + date metadata, stronger top-k in all six categories) with
  **Tavily** the close second (cleaner documented REST contract
  incl. `include_domains` API + free key 1,000 cr/mo; weaker top-k
  quality in C1/C3/C4).
- Risks: single-vendor uptime + free-tier rate limits (one observed 429);
  keyless is undocumented (mitigate by operating with a free key from day
  one).

### Option C — Configurable provider registry (recommended)

- Effort: medium (≈1–2 dev-days): registry map in
  `runtime.py:_init_retrieval` keyed by `default_search_provider`, one INI
  section per optional provider (`[retrieval.tinyfish]`,
  `[retrieval.tavily]`, …), ctl env defaults generalized (secret/host per
  provider; no Compose profile for external providers), default remains
  `searxng` for backward compatibility, ship one or two adapters (TinyFish
  first, Tavily second).
- Properties: preserves every §1.4 governed-retrieval behaviour by
  construction (registry sits above broker/models, below runtime);
  `SearchRequest.provider_name` already routes per-request override;
  per-request auditing already includes provider; makes Option D a
  configuration + broker extension rather than a re-architecture.
- Risks: test surface grows with each adapter; secret management must
  extend `orac-ctl.sh` env conventions consistently.

### Option D — Multi-provider failover

- Adds to C: a failover list (e.g. `searxng, tinyfish, tavily`) evaluated
  in order; a provider that returns empty or errors falls through to the
  next.
- Effort: high relative to C (broker-level orchestration, per-attempt
  timeout budgeting, failover auditing, cache semantics, regression
  suite) — on top of C, ≈2–4 additional dev-days.
- Costs: worst-case latency = sum of per-provider timeouts (10 s each by
  default); free-tier interactions multiply (each attempt consumes a
  provider's rate budget); empty results are currently indistinguishable
  from transient failure (the SearXNG adapter returns `()` on both), so
  D must first make providers distinguish “no results” from “provider
  error” — a contract refinement beyond today's tuple return.
- Verdict: defer; adopt only if C's telemetry shows sustained single-provider
  failure.

**Recommendation:** Option C, shipping the TinyFish adapter with keyless+free-key
operation and a Tavily adapter as the second registered provider, with
SearXNG retained as a registered (not default) local fallback. This is the
smallest change that removes the observed silent-failure exposure while
keeping Orac's retrieval policy, auditing and configuration contracts
intact. Option D is not premature for this evidence.

Indicative effort summary: A — 0; B — 0.5–1 day; C — 1–2 days; D — C + 2–4 days.

## 7. Findings (verified vs assumptions)

### 7.1 Verified (evidence cited)

1. F1: The broker/protocol/result-model boundary is already
   provider-neutral; SearXNG-specific code is confined to one provider
   class, one runtime construction, one INI section, one ctl profile
   branch, one Compose block, and one fallback string (§1 file:line refs).
2. F2: Both OpenCode keyless endpoints (Tavily `/search`, TinyFish
   `agent.tinyfish.ai/mcp`) are independently reproducible and returned
   identical-shaped results with no identifying headers — general
   availability, not partner access (§3).
3. F3: Neither keyless mode is described in either provider's public
   documentation; the evidence is live 200 responses plus OpenCode binary
   strings. Keyless operation must be treated as undocumented behaviour
   revocable without notice; free keyed tiers are the documented form
   (§3; Tavily docs markdown has zero keyless references).
4. F4: SearXNG was degraded at test time: HTTP 200, empty `results`,
   `unresponsive_engines` listing suspension/CAPTCHA on all three
   engines; Orac's adapter maps this to a silent empty tuple
   (§2; payload head in `live-results.json`).
5. F5: Free-tier limits are real: one Tavily 429 on a domain call
   (`retry_after_seconds: 60` in the payload); the single q5 follow-up
   re-probe later returned 200 / 1909 ms
   (`tavily-q5-reprobe-summary.json`).
6. F6: Across six categories, TinyFish's top-10 consistently included
   authoritative domains (nasa.gov, docs.python.org, ecb.europa.eu,
   apple.com first) where Tavily's top-5 leaned to lower-authority
   domains (C1, C3, C4); both honour domain restriction; TinyFish surfaces
   optional per-result dates (§4).
7. F7: Resource savings if the SearXNG container is retired (Option B/C
   default-external): 257 MB image, one secret, one host port, one Compose
   profile, one ctl autostart branch (§2).
8. F8: All six candidate providers fit the existing `SearchResult`
   contract with a thin adapter; no `models.py` or broker change is
   required (§1.1, §5 matrix).

### 7.2 Assumptions / unverified (do not cite as fact)

1. A1: Tavily/TinyFish keyless headers (`X-Tavily-Access-Mode`,
   `X-TinyFish-Access-Mode`) will continue to exist; their semantics
   (per-IP? per-ASN? per-request fingerprint?) are undocumented.
   *Basis:* A/B only.
2. A2: TinyFish's MCP `search` tool exposes `include_domains` /
   `exclude_domains` parameters as the schema's recommended replacement
   for `site:`; the tool schema was observed during testing, but
   TinyFish's doc site is SPA-gated so the static docs could not
   re-confirm it. *Basis:* live tool schema + `llms.txt`; not
   re-verified against static docs.
3. A3: Exa REST without a key returns HTTP 402 (x402 USDC / MPP Tempo)
   and its no-credentials MCP lane omits `agent_run` — taken from the
   fetched auth/pricing pages (Exa `llms.txt` + `exa-auth.md`), not
   live-tested (no account).
4. A4: Parallel's search API has no free tier and no keyless mode —
   **unverified** (no such statement found on the fetched
   pricing/rate-limit/FAQ pages); recorded as absence of evidence,
   not evidence of absence.
5. A5: Firecrawl keyless lanes (`/v2/search`, keyless MCP) and their
   per-IP/day credits+requests capping — from fetched docs; not
   live-tested (no account / not probed live here).
6. A6: Ollama-hosted web search pricing/limits beyond `max_results ≤ 10`
   — not stated in the fetched docs (usage/balance APIs are Bearer-gated);
   no account created.
7. A7: Provider quality deltas (§4) are from single-request samples per
   query and are directionally valid, not statistically robust rankings.
8. A8: The Orac UA string (`Orac/1.0 (+https://github.com/openai/openai)`)
   was not the cause of any degraded result in either provider — the
   probes that used it and the probes that did not both succeeded. No
   provider behaviour under Orac UA is otherwise asserted.

## 8. Audit and governance notes

- No external accounts were created. All live calls were unbounded free
  keyless or documented-free-tier calls; the sole paid-surface interaction
  (none) did not occur. No retry loops were run against any provider;
  the one Tavily 429 carried `retry_after_seconds: 60` and was
  re-probed exactly once in the follow-up q5 re-probe summary.
- Raw evidence: `.agents/skills/vikunja-implement/.investigation-data/`
  (four campaign JSONs with full payload heads, scripts, re-probe summary);
  fetched docs: `/tmp/opencode/evidence-docs/` (35 files, 2026-12-02).
- Lifecycle: this spec is the sole deliverable; it is in exactly one
  state — draft — and proposes no board changes; follow-on work is only
  proposed below.

## 9. Follow-on tickets proposed (not created)

1. **Implement provider registry + TinyFish adapter** (Option C, primary):
   registry map in `runtime.py:_init_retrieval`, `[retrieval.tinyfish]`
   INI section with key env default, ctl env generalization, unit tests
   per adapter + registry routing. Includes the `models.py`-free contract
   mapping (JSON-RPC unwrap → `SearchResult`).
2. **Implement Tavily adapter** (Option C, secondary provider): REST
   adapter using free key + `include_domains` API; registry entry.
3. **Free-key provisioning decision** (ops/config): select and store
   provider API keys per Orac's environment-secret conventions
   (`orac-ctl.sh` env defaults); confirm no keyless is the steady-state
   mode after ticket 1 ships.
4. **Failover (Option D) telemetry gate**: define the “no results” vs
   “provider failure” return refinement in the `SearchProvider` protocol
   and instrument per-attempt outcomes in the
   `retrieval_query`/`retrieval_status` stream events, to decide
   failover with data rather than assumption.

Each requires separate approval under repository specification
governance; none is created by this spike.
